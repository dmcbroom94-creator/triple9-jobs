import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('tal', Path(__file__).resolve().parents[1] / 'collectors' / 'tal.py')
tal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tal)

ROBOTS = 'User-agent: *\nDisallow: /*/ats/\nCrawl-delay: 10\n'
BASE = 'https://asp.tal.net/vx/lang-en-GB/mobile-0/appcentre-13/brand-3/candidate/so/pm/6/pl/24/opp/'
URL1 = BASE + '111-Police-Constable-Transferee/en-GB'
URL2 = BASE + '222-Emergency-Call-Handler-Dispatcher/en-GB'
OLD = BASE + '999-Previous-Job/en-GB'
PAGE2 = tal.BOARD + '?page=2'


def row(oid, title, url):
    return '<tr class="search_res details_row" data-oppid="%s"><td><a class="subject" href="%s">%s</a></td></tr>' % (oid, url, title)


def board(rows, next_url=None, extra=''):
    nxt = '<div class="pagination"><a rel="next" href="%s">Next</a></div>' % next_url if next_url else ''
    return '<html><div class="search-results"><div id="results_list"><table class="solr_search_list">%s</table>%s</div>%s</div><span>End of search results</span></html>' % (''.join(rows), extra, nxt)


def field(name, value):
    return '<div class="form-group"><span class="hform_lbl_text">%s</span><div class="form_value"><div class="form-control-static">%s</div></div></div>' % (name, value)


def detail(title='Police Constable Transferee', oid='111', closing='31/12/2099, 23:55', apply=True, salary='£32,256 - £52,014', location='Forcewide'):
    date_field = field('Closing date', closing) if closing is not None else ''
    submit = '<form class="apply-form" action="%s%s/apply/en-GB"><input type="submit" value="Apply"></form>' % (BASE, oid) if apply else ''
    return '<html><div id="vac_desc"><h1>%s</h1>%s%s%s%s</div>%s</html>' % (title, field('Location', location), field('Salary', salary) if salary is not None else '', field('Rank', 'Constable'), date_field, submit)


class Response:
    def __init__(self, body, status=200):
        self.text = body
        self.content = body.encode()
        self.status_code = status
        self.headers = {'Content-Type': 'text/html'}


class Session:
    def __init__(self, mapping):
        self.mapping, self.calls, self.headers = mapping, [], {}

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        value = self.mapping.get(url)
        if value is None:
            raise OSError('unexpected fixture URL: ' + url)
        if isinstance(value, BaseException):
            raise value
        return value if isinstance(value, Response) else Response(value)


def fixtures():
    return {tal.ROBOTS: ROBOTS, tal.BOARD: board([row('111', 'Police Constable Transferee', URL1)]), URL1: detail()}


def scan(mapping, existing=(), **kwargs):
    session = Session(mapping)
    return tal.run(existing, session=session, sleep=lambda _: None, **kwargs), session


class TalTests(unittest.TestCase):
    def test_verified_discovery_uses_detail_and_serializes(self):
        r, sess = scan(fixtures())
        self.assertTrue(r['sources'][0]['success'], r)
        job = r['sources'][0]['jobs'][0]
        self.assertEqual(job['pay'], '£32,256 - £52,014')
        self.assertEqual(job['closes'], 'Closes 31 Dec 2099')
        self.assertEqual((job['cat'], job['ptype'], job['sourceJobId']), ('police', 'officer', '111'))
        self.assertEqual(job['region'], 'sw')  # staged: collector now emits the tenant region, matching the curated feed
        self.assertTrue(job['lastCheckedAt'].endswith('Z'))
        self.assertFalse({'ranks', 'hours', 'pmin', 'pmax'} & set(job))
        self.assertEqual(r['closed_urls'], [])
        self.assertEqual([x[0] for x in sess.calls], [tal.ROBOTS, tal.BOARD, URL1])
        self.assertTrue(all(not args['allow_redirects'] for _, args in sess.calls))
        json.dumps(r)

    def test_pagination_and_duplicate_ids(self):
        f = fixtures()
        f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)], PAGE2)
        f[PAGE2] = board([row('111', 'Police Constable Transferee', URL1), row('222', 'Emergency Call Handler / Dispatcher', URL2)])
        f[URL2] = detail('Emergency Call Handler / Dispatcher', '222')
        r, session = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual([x['sourceJobId'] for x in r['sources'][0]['jobs']], ['111', '222'])
        self.assertEqual(r['sources'][0]['jobs'][1]['cat'], 'control')
        self.assertNotIn('ptype', r['sources'][0]['jobs'][1])
        self.assertEqual([u for u, _ in session.calls].count(URL1), 1)

    def test_pagination_failure_discards_partial(self):
        f = fixtures()
        f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)], PAGE2)
        f[PAGE2] = Response('denied', 403)
        r, _ = scan(f)
        self.assertFalse(r['sources'][0]['success'])
        self.assertEqual(r['sources'][0]['jobs'], [])
        self.assertIn('403', r['sources'][0]['error'])

    def test_loop_and_unknown_pagination_are_failures(self):
        f = fixtures(); f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)], tal.BOARD)
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])
        f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)]) + '<div class="pagination"><button>Next</button></div>'
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])

    def test_mismatched_count_or_layout_fail(self):
        f = fixtures(); f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)], extra='Showing 1 to 1 of 2')
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])
        f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1)]).replace('End of search results', 'Results')
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])
        f[tal.BOARD] = '<html>captcha</html>'
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])

    def test_http_200_and_future_date_are_not_open(self):
        f = fixtures(); f[URL1] = detail(apply=False)
        r, _ = scan(f)
        self.assertFalse(r['sources'][0]['success'])
        self.assertIn('open application', r['sources'][0]['error'])
        self.assertEqual(r['sources'][0]['jobs'], [])

    def test_disabled_apply_is_not_open(self):
        f = fixtures(); f[URL1] = detail().replace('type="submit"', 'type="submit" disabled')
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])

    def test_no_date_only_when_open(self):
        f = fixtures(); f[URL1] = detail(closing=None, salary=None)
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        j = r['sources'][0]['jobs'][0]
        self.assertEqual(j['closes'], 'Open – see advert')
        self.assertEqual(j['pay'], 'See advert')

    def test_bad_or_past_dates_fail(self):
        for bad in ('31/02/2099, 23:55', 'some future day', '01/01/2000'):
            f = fixtures(); f[URL1] = detail(closing=bad)
            r, _ = scan(f)
            self.assertFalse(r['sources'][0]['success'], bad)
            self.assertFalse(r['sources'][0]['jobs'])

    def test_explicit_closed_existing_only(self):
        f = fixtures(); f[OLD] = '<html><p>Sorry, this vacancy has now closed.</p></html>'
        r, _ = scan(f, [OLD, OLD, 'https://evil.invalid/opp/999'])
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['closed_urls'], [OLD])

    def test_oleeo_closed_wording_marks_closed(self):
        # Regression 8 Dec 2026: Oleeo's real closed pages say "This vacancy
        # has now closed to new applicants, ..." and "This vacancy is closed
        # to applications." -- the old patterns missed both, so re-checking a
        # closed legacy advert failed the whole Avon scan.
        for wording in ('<html><div id="vac_desc"><h1>Police Constable Transferee</h1><p>This vacancy has now closed to new applicants, if you like to be kept informed of other opportunities we have then why not register for our Talent Banks:</p><p>This vacancy is closed to applications.</p></div></html>',
                        '<html><div id="vac_desc"><h1>Police Constable Transferee</h1><p>This vacancy is closed to applications.</p></div></html>'):
            f = fixtures(); f[OLD] = wording
            r, _ = scan(f, [OLD])
            self.assertTrue(r['sources'][0]['success'], r)
            self.assertEqual(r['closed_urls'], [OLD])

    def test_excluded_title_without_apply_control_marks_closed(self):
        # Regression 8 Dec 2026 (Staffordshire): legacy entries 2896 Special
        # Constable and 2977 On-Call Firefighter expression of interest have
        # no Apply control. Re-checking them raised "no explicit open
        # application control" and failed the whole tenant; they must leave
        # the feed as closed instead.
        for title in ('Special Constable', 'On-Call Firefighter - Expression of Interest'):
            f = fixtures(); f[OLD] = detail(title=title, apply=False)
            r, _ = scan(f, [OLD])
            self.assertTrue(r['sources'][0]['success'], r)
            self.assertEqual(r['closed_urls'], [OLD])

    def test_timeout_or_404_never_closes(self):
        for failure in (Response('not found', 404), Response('forbidden', 403), TimeoutError('timeout')):
            f = fixtures(); f[OLD] = failure
            r, _ = scan(f, [OLD])
            self.assertFalse(r['sources'][0]['success'])
            self.assertEqual(r['closed_urls'], [])
            self.assertEqual(r['sources'][0]['jobs'], [])

    def test_general_early_close_warning_does_not_mark_closed(self):
        f = fixtures(); f[OLD] = '<html><p>We reserve the right to close this vacancy early.</p></html>'
        r, _ = scan(f, [OLD]); self.assertFalse(r['sources'][0]['success']); self.assertEqual(r['closed_urls'], [])

    def test_robots_disallow_and_delay(self):
        f = fixtures(); f[tal.ROBOTS] = 'User-agent: *\nDisallow: /vx/\nCrawl-delay: 10\n'
        r, sess = scan(f)
        self.assertFalse(r['sources'][0]['success'])
        self.assertEqual(len(sess.calls), 1)
        self.assertIn('robots', r['sources'][0]['error'])
        rules, delay = tal._robots_rules('User-agent: *\nDisallow: /*/ats/\nCrawl-delay: 17\n')
        self.assertEqual(delay, 17)
        self.assertFalse(tal._allowed('https://asp.tal.net/vx/ats/private', rules))
        self.assertTrue(tal._allowed(tal.BOARD, rules))

    def test_reject_unsafe_and_redirects(self):
        for unsafe in ('https://asp.tal.net.evil.test/vx/a', 'http://asp.tal.net/vx/a', 'https://asp.tal.net@evil.test/vx/a', 'https://asp.tal.net/vx/%2e%2e/private'):
            with self.assertRaises(tal.SourceError): tal._url(unsafe)
        f = fixtures(); f[tal.BOARD] = Response('', 302)
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])

    def test_conflicting_or_forged_ids_and_titles_fail(self):
        f = fixtures(); f[tal.BOARD] = board([row('333', 'Police Constable Transferee', URL1)])
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])
        f = fixtures(); f[URL1] = detail(title='Different Role')
        r, _ = scan(f); self.assertFalse(r['sources'][0]['success'])

    def test_ambiguous_roles_are_skipped(self):
        f = fixtures(); f[tal.BOARD] = board([row('111', 'Police Constable Volunteer', URL1)])
        r, session = scan(f)
        self.assertTrue(r['sources'][0]['success']); self.assertEqual(r['sources'][0]['jobs'], [])
        self.assertEqual(len(session.calls), 2)

    def test_officer_title_without_officer_rank_is_skipped(self):
        f = fixtures(); f[URL1] = detail().replace(field('Rank', 'Constable'), field('Rank', 'Staff'))
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success']); self.assertEqual(r['sources'][0]['jobs'], [])

    def test_detective_sergeant_rank_field_contradiction_only(self):
        # Widened 11 Dec 2026: the Rank field only vetoes an officer title
        # when it contradicts it (Staff/PCSO). A lagging Constable rank on a
        # Detective Sergeant advert no longer drops a real vacancy.
        url = BASE + '2164-Detective-Sergeant/en-GB'
        f = {tal.ROBOTS: ROBOTS, tal.BOARD: board([row('2164', 'Detective Sergeant', url)]), url: detail('Detective Sergeant', '2164').replace(field('Rank', 'Constable'), field('Rank', 'Sergeant'))}
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['sources'][0]['jobs'][0]['sourceJobId'], '2164')
        f[url] = detail('Detective Sergeant', '2164')
        r, _ = scan(f)
        self.assertEqual([j['sourceJobId'] for j in r['sources'][0]['jobs']], ['2164'])
        f[url] = detail('Detective Sergeant', '2164').replace(field('Rank', 'Constable'), field('Rank', 'Staff'))
        r, _ = scan(f)
        self.assertEqual(r['sources'][0]['jobs'], [])

    def test_unrecognised_robots_response_fails_closed(self):
        f = fixtures(); f[tal.ROBOTS] = '<html>temporary access challenge</html>'
        r, session = scan(f)
        self.assertFalse(r['sources'][0]['success']); self.assertEqual(len(session.calls), 1)

    def test_detail_request_limit_marks_incomplete(self):
        f = fixtures(); f[tal.BOARD] = board([row('111', 'Police Constable Transferee', URL1), row('222', 'Emergency Call Handler / Dispatcher', URL2)])
        r, _ = scan(f, max_detail_requests=1)
        self.assertFalse(r['sources'][0]['success']); self.assertEqual(r['sources'][0]['jobs'], [])

    def test_missing_dependencies_report_error(self):
        old = tal.requests
        try:
            tal.requests = None
            r = tal.run()
            self.assertFalse(r['sources'][0]['success'])
            self.assertIn('dependency', r['sources'][0]['error'])
        finally:
            tal.requests = old

    def test_transferee_titles_are_officer_roles(self):
        # FIX 11 Dec 2026: all four live West Yorkshire transferee titles
        # were rejected by _kind, so the vacancies never reached the feed.
        for title in ('Transferees - Uniformed Officers (Q3)',
                      'Transferee - Detective Constable (Q3)',
                      'Transferee - Detective Sergeant (Q3)',
                      'Transferee - Detective Inspector (Q3)',
                      'TR05 Transferees - Police Constable',
                      'Rejoiner - Police Constable'):
            self.assertEqual(tal._kind(title), 'police', title)
        # Widened 11 Dec 2026 (Dan): staff transferee titles are admitted
        # as police-staff, never as officers.
        for title in ('Transferee - Police Staff Investigator',
                      'Transferee - Police Staff',
                      'Transferee - PCSO'):
            self.assertEqual(tal._classify(title), {'cat': 'police', 'ptype': 'staff'}, title)
        # A rank-less transferee title needs the advert text to prove it is
        # an officer role; without it, it is staff, not an officer vacancy.
        self.assertEqual(tal._classify('TR08 Transferees - Various Non-Armed Roles')['ptype'], 'staff')
        self.assertEqual(tal._classify('TR08 Transferees - Various Non-Armed Roles',
                                       'Transferee Constables, Sergeants and Inspectors including Detectives')['ptype'], 'officer')
        self.assertIsNone(tal._kind('Police Constable Volunteer'))
        self.assertEqual(tal._kind('Police Constable Transferee'), 'police')

    def test_widened_classification_admissions(self):
        # Widened 11 Dec 2026 (Dan): entry routes, all ranks, staff,
        # control variants, PCSO and labelled volunteers. Titles modelled
        # on the live boards scanned 11 Dec 2026.
        officer_new = ('Student Officer - PCEP Uniform (December Campaign)',
                       'Student Officer - PCEP Detective (December Campaign)',
                       'Police Constable Degree Apprenticeship (PCDA)',
                       'PCDA – Police Constable Degree Apprenticeship September 2027',
                       'Detective Constable Degree Holder Entry Programme (DCDHEP)',
                       'Police Constable - Degree Holder Entry Programme (DHEP)',
                       'Professional Policing Degree (PPD) Programme',
                       'Trainee Detective Constable – new recruits (PCEP DC pathway)',
                       'Police Constable New Recruit',
                       'Police and Detective Constable - PCEP/DCEP/PCDA')
        for title in officer_new:
            self.assertEqual(tal._classify(title),
                             {'cat': 'police', 'ptype': 'officer', 'entry': 'new'}, title)
        officer = ('Detective Constable', 'Detective Inspector', 'Detective Chief Inspector',
                   'Chief Superintendent Promotion Process 2027',
                   'Sergeant Promotion Process - External',
                   'Transferee - Inspectors and Detective Inspectors',
                   'Transferee Opportunities - Armed Response Vehicle Officer',
                   'Transferee Opportunities - PC - Neighbourhood Only',
                   'Transferee Opportunities - DC Only',
                   'PC- Accredited National Firearms Instructor (Transferee)',
                   'DC Investigator Surveillance - SWROCU',
                   'PC Investigator Surveillance – SWROCU',
                   'Rejoiner July 2027 - Police Constable',
                   'Police Officer Rejoiner', 'Sergeants - Transferee (DP 26a)')
        for title in officer:
            self.assertEqual(tal._classify(title), {'cat': 'police', 'ptype': 'officer'}, title)
        staff = ('Police Staff Investigator (PSI) - PIP level 2',
                 'Custody Detention Officer', 'Digital Forensic Investigator',
                 'Crime Intelligence Analyst', 'Fingerprint Officer',
                 'Forensic Collision Investigator', 'Intelligence Development Officer (Non-Designated)',
                 'Police Community Support Officer (PCSO)', 'Transferee - PCSO',
                 'Staff - HR Adviser', 'HR Advisor', 'Executive Assistant',
                 'Investigator (Adecco Recruitment Agency)', 'Police Lawyer - Hybrid Working',
                 'NPAS Line Pilot Fixed Wing', 'CAD Officer'.replace('CAD', 'Evidence'),
                 'Volunteer Coordinator', 'Community Safety Team Volunteer Coordinator')
        for title in staff:
            self.assertEqual(tal._classify(title), {'cat': 'police', 'ptype': 'staff'}, title)
        control = ('Emergency Call Handler / Dispatcher', '999 Contact Handler',
                   '999 Contact Management & Dispatch Operator',
                   'Force Contact Centre Operator', 'OCC Communications Officer',
                   'OCC (Operations & Communications Centre) Contact Handler',
                   'CAD Officer', 'Contact Officer (999/101 call handler)')
        for title in control:
            self.assertEqual(tal._classify(title), {'cat': 'control'}, title)
        for title in ('Special Constable', 'Special Constable 2026 (Q4)',
                      'Special Police Constable (Unpaid Voluntary Role) September 2027',
                      'Special Constable - Transferee'):
            self.assertEqual(tal._classify(title),
                             {'cat': 'volunteer', 'ptype': 'officer', 'entry': 'volunteer'}, title)
        for title in ('Police Chaplaincy Volunteer - Forcewide', 'Community Safety Volunteer',
                      'Band Volunteer Musician', 'Welfare & Logistical Support Volunteer',
                      'Volunteer Police Cadet Leader'):
            self.assertEqual(tal._classify(title),
                             {'cat': 'volunteer', 'ptype': 'staff', 'entry': 'volunteer'}, title)

    def test_widened_classification_rejections(self):
        # Junk stays out: campaign/talent pages, events, placements and
        # unlabelled volunteer roles are not vacancies.
        for title in ('Talent Bank – Transferee Police Inspector',
                      'Register your interest - Police Constable',
                      'Expression of Interest - Special Constable (Volunteer Police Officer)',
                      'Police Constable Recruitment Event', 'Open Day - Control Room',
                      'OPCC Intern', 'Work Experience Placement',
                      'Cadet Leader', 'Assistant Cadet Leader',
                      'Police Constable Volunteer', 'Internal Only - HR Advisor'):
            self.assertIsNone(tal._classify(title), title)

    def test_board_organisation_column_names_real_force(self):
        # SHRSC serves Derbyshire + Leicestershire + OPCC from one board;
        # the Organisation column must name each job's real force.
        shrsc = tal.TENANTS['shrsc']
        base = 'https://shrsc.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/so/pm/6/pl/1/opp/'
        url = base + '10359-Custody-Detention-Officer/en-GB'
        header = '<tr><td>Closing Date</td><td>Title</td><td>Location</td><td>Organisation</td></tr>'
        row_html = ('<tr class="search_res details_row" data-oppid="10359"><td>23 Dec 2026</td>'
                    '<td><a class="subject" href="%s">Custody Detention Officer</a></td>'
                    '<td>Forcewide</td><td>Derbyshire Constabulary</td></tr>' % url)
        board_html = ('<html><div id="results_list"><table class="solr_search_list">%s%s</table></div>'
                      '<span>End of search results</span></html>' % (header, row_html))
        submit = '<form class="apply-form" action="%s10359/apply/en-GB"><input type="submit" value="Apply"></form>' % base
        detail_html = ('<html><div id="vac_desc"><h1>Custody Detention Officer</h1>%s%s%s</div>%s</html>'
                       % (field('Location', 'Forcewide'), field('Rank', 'Staff'),
                          field('Closing date', '31/12/2099, 23:55'), submit))
        f = {'https://shrsc.tal.net/robots.txt': ROBOTS, shrsc.board: board_html, url: detail_html}
        r, _ = scan(f, tenants=['shrsc'])
        self.assertTrue(r['sources'][0]['success'], r)
        job = r['sources'][0]['jobs'][0]
        self.assertEqual((job['org'], job['cat'], job['ptype']), ('Derbyshire Constabulary', 'police', 'staff'))

    def test_detail_field_variants_from_live_boards(self):
        # Live-board variants found 11 Dec 2026 dry-run: Northamptonshire
        # labels the field "Closing date*", Lincolnshire lists two
        # Location fields, SHRSC salary can be "N/A - N/A", and several
        # tenants publish the closing date only on the board row.
        url = BASE + '360-Project-Support-Officer/en-GB'
        header = '<tr><td>Closing Date</td><td>Title</td></tr>'
        row_html = ('<tr class="search_res details_row" data-oppid="360"><td>10 Jan 2099 23:55 GMT</td>'
                    '<td><a class="subject" href="%s">Project Support Officer</a></td></tr>' % url)
        board_html = ('<html><div id="results_list"><table class="solr_search_list">%s%s</table></div>'
                      '<span>End of search results</span></html>' % (header, row_html))
        detail_html = detail('Project Support Officer', '360', closing=None, salary='N/A - N/A')
        detail_html = detail_html.replace(field('Location', 'Forcewide'),
                                          field('Location', 'Headquarters, Nettleham, Other') + field('Location', 'Hybrid'))
        f = {tal.ROBOTS: ROBOTS, tal.BOARD: board_html, url: detail_html}
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        job = r['sources'][0]['jobs'][0]
        self.assertEqual(job['place'], 'Headquarters, Nettleham, Other / Hybrid')
        self.assertEqual(job['closes'], 'Closes 10 Jan 2099')
        self.assertEqual(job['pay'], 'See advert')
        self.assertEqual((job['cat'], job['ptype']), ('police', 'staff'))
        # West Mercia prose: "The closing date for this post is 12 noon
        # on Tuesday 15th December 2099" (live wording, 11 Dec 2026).
        f = {tal.ROBOTS: ROBOTS, tal.BOARD: board([row('111', 'Police Constable Transferee', URL1)]),
             URL1: detail(closing=None).replace('</div><form',
                 '<p>The closing date for this post is 12 noon on Tuesday 15th December 2099</p></div><form')}
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['sources'][0]['jobs'][0]['closes'], 'Closes 15 Dec 2099')
        # "Closing date*" label parses as the closing-date field.
        f = fixtures()
        f[URL1] = detail().replace('Closing date', 'Closing date*')
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['sources'][0]['jobs'][0]['closes'], 'Closes 31 Dec 2099')

    def test_westyorkshire_postings_are_collected(self):
        # FIX 11 Dec 2026: the four transferee vacancies live only as TAL
        # postings links, not on the board. Since the 11 Dec 2026 widening
        # the board's staff/special rows are collected too (staff ptype,
        # special labelled volunteer), and discovery failing (unmapped
        # pages) must not fail the scan -- the seeds carry it.
        r, _ = scan(wyp_fixtures(), tenants=['westyorkshirepolice'])
        self.assertTrue(r['sources'][0]['success'], r)
        jobs = r['sources'][0]['jobs']
        self.assertEqual([j['sourceJobId'] for j in jobs],
                         ['8001', '8002', 'posting-3188', 'posting-3189', 'posting-3190', 'posting-3191'])
        self.assertEqual((jobs[0]['cat'], jobs[0]['ptype']), ('police', 'staff'))
        self.assertEqual((jobs[1]['cat'], jobs[1]['ptype'], jobs[1]['entry']), ('volunteer', 'officer', 'volunteer'))
        self.assertEqual([j['title'] for j in jobs[2:]],
                         ['Transferees - Uniformed Officers (Q3)',
                          'Transferee - Detective Constable (Q3)',
                          'Transferee - Detective Sergeant (Q3)',
                          'Transferee - Detective Inspector (Q3)'])
        for j in jobs[2:]:
            self.assertEqual((j['cat'], j['ptype'], j['org'], j['region']), ('police', 'officer', 'West Yorkshire Police', 'ne'))
            self.assertEqual(j['closes'], 'Closes 31 Dec 2026')
            self.assertEqual(j['pay'], 'See advert')
            self.assertEqual(j['source'], 'westyorkshirepolice_oleeo')
            self.assertTrue(j['lastCheckedAt'].endswith('Z'))
        self.assertEqual(jobs[2]['place'], 'Forcewide')
        self.assertEqual(jobs[3]['place'], 'Various')
        self.assertEqual(r['closed_urls'], [])
        json.dumps(r)

    def test_closed_postings_advert_leaves_feed(self):
        # Regression 11 Dec 2026: closed postings pages say "This
        # opportunity is closed to applications." -- the old closed
        # patterns only knew "vacancy", so TR08 was not recognised.
        f = wyp_fixtures()
        f[WYP_POST + '3188'] = closed_posting('3188', 'Transferees - Uniformed Officers (Q3)')
        r, _ = scan(f, [WYP_POST + '3188'], tenants=['westyorkshirepolice'])
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual([j['sourceJobId'] for j in r['sources'][0]['jobs']],
                         ['8001', '8002', 'posting-3189', 'posting-3190', 'posting-3191'])
        self.assertEqual(r['closed_urls'], [WYP_POST + '3188'])

    def test_postings_discovery_finds_unseeded_advert(self):
        f = wyp_fixtures()
        for page in tal.DISCOVERY_PAGES['westyorkshirepolice']:
            f[page] = ('<html><body><a href="%s3195">Apply for the Detective Constable role now</a>'
                       '</body></html>') % WYP_POST
        f[WYP_POST + '3195'] = posting('3195', 'Transferee - Police Constable (Q4)')
        r, _ = scan(f, tenants=['westyorkshirepolice'])
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertIn('posting-3195', [j['sourceJobId'] for j in r['sources'][0]['jobs']])

    def test_postings_discovery_failure_is_not_fatal(self):
        f = wyp_fixtures()
        pages = tal.DISCOVERY_PAGES['westyorkshirepolice']
        f[pages[0]] = Response('forbidden', 403)
        r, _ = scan(f, tenants=['westyorkshirepolice'])
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(len(r['sources'][0]['jobs']), 6)



class Phase2TenantTests(unittest.TestCase):
    """Phase 2 tenants (11 Dec 2026): shared-board org parsing and the
    detail-layout variants found on the newly added boards."""

    def test_phase2_tenants_configured(self):
        expected = {
            'hampshire-constabulary': ('Hampshire & Isle of Wight Constabulary', 'se', 'solr'),
            'wiltshireconstabulary': ('Wiltshire Police', 'sw', 'links'),
            'lancashireconstabulary': ('Lancashire Constabulary', 'nw', 'links'),
            'cheshirepolice': ('Cheshire Constabulary', 'nw', 'links'),
            'greatermanchesterpolice': ('Greater Manchester Police', 'nw', 'solr'),
            'policescotland-spacareers': ('Police Scotland', 'sco', 'links'),
            'southwales': ('South Wales Police', 'wal', 'links'),
            'northwales': ('North Wales Police', 'wal', 'links'),
            'gwent': ('Gwent Police', 'wal', 'links'),
            'dyfedpowys': ('Dyfed-Powys Police', 'wal', 'links'),
            'dcpanddp-jobs': ('Devon & Cornwall Police and Dorset Police', 'sw', 'solr'),
            'norfolkandsuffolk': ('Norfolk Constabulary and Suffolk Constabulary', 'east', 'solr'),
        }
        for key, (org, region, layout) in expected.items():
            tenant = tal.TENANTS[key]
            self.assertEqual((tenant.org, tenant.region, tenant.layout), (org, region, layout), key)
            self.assertTrue(tenant.board.startswith('https://' + tenant.host + '/vx/'), key)
        # Source IDs must be unique: the runner rejects duplicate source IDs.
        sources = [t.source for t in tal.TENANTS.values()]
        self.assertEqual(len(sources), len(set(sources)))
        # Unverified boards stay out until a dry run proves them.
        for absent in ('thamesvalleypolice', 'bch', 'tri-force', 'policecareers'):
            self.assertNotIn(absent, tal.TENANTS)

    def _solr_scan(self, tenant_key, oid, title, detail_html, header='<tr><td>Title</td></tr>'):
        tenant = tal.TENANTS[tenant_key]
        from urllib.parse import urlsplit
        parts = urlsplit(tenant.board)
        base = 'https://%s/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/so/pm/6/pl/1/opp/' % tenant.host
        url = base + oid + '-Role/en-GB'
        row_html = ('<tr class="search_res details_row" data-oppid="%s"><td>'
                    '<a class="subject" href="%s">%s</a></td></tr>' % (oid, url, title))
        board_html = ('<html><div id="results_list"><table class="solr_search_list">%s%s</table></div>'
                      '<span>End of search results</span></html>' % (header, row_html))
        detail_html = detail_html.replace('{BASE}', base).replace('{OID}', oid)
        f = {'https://%s/robots.txt' % tenant.host: ROBOTS, tenant.board: board_html, url: detail_html}
        r, _ = scan(f, tenants=[tenant_key])
        self.assertTrue(r['sources'][0]['success'], r)
        return r['sources'][0]['jobs'][0]

    def test_employing_force_field_names_real_force(self):
        # Devon & Cornwall + Dorset shared board: "Employing Force: Dorset"
        # must publish as Dorset Police, not the shared tenant label.
        detail_html = ('<html><div id="vac_desc"><h1>Police Enquiry Officer</h1>%s%s%s%s</div>'
                       '<form class="apply-form" action="{BASE}{OID}/apply/en-GB">'
                       '<input type="submit" value="Apply"></form></html>'
                       % (field('Employing Force', 'Dorset'), field('Location', 'Weymouth'),
                          field('Salary', 'Starts at £28,158 per annum'),
                          field('Closing Date', '31/12/2099, 12:00')))
        job = self._solr_scan('dcpanddp-jobs', '7894', 'Police Enquiry Officer', detail_html)
        self.assertEqual(job['org'], 'Dorset Police')
        self.assertEqual(job['closes'], 'Closes 31 Dec 2099')

    def test_prose_only_advert_facts(self):
        # Some DCP adverts have no structured fields; org/location/salary
        # are prose ("with Devon & Cornwall Police based at ...").
        detail_html = ('<html><div id="vac_desc"><h1>DBS Vetting Officer</h1>'
                       '<p>We are welcoming applications for the role of DBS Vetting Officer '
                       'with Devon &amp; Cornwall Police based at the following location(s): '
                       'Police Headquarters, Exeter Salary: Grade 3 - Starts at £26,613 rising '
                       'by yearly increments to a maximum of £27,639 per annum Please note that '
                       'the above salary is based on working 37 hours per week.</p></div>'
                       '<form class="apply-form" action="{BASE}{OID}/apply/en-GB">'
                       '<input type="submit" value="Apply"></form></html>')
        job = self._solr_scan('dcpanddp-jobs', '7794', 'DBS Vetting Officer', detail_html)
        self.assertEqual(job['org'], 'Devon & Cornwall Police')
        self.assertEqual(job['place'], 'Police Headquarters, Exeter')
        self.assertIn('£26,613', job['pay'])
        self.assertNotIn('Please note', job['pay'])
        self.assertEqual(job['closes'], 'Open – see advert')

    def test_norfolk_suffolk_org_from_location_suffix(self):
        # Joint board: location suffix names the force; "Salary range" is
        # the salary label; a both-counties job keeps the shared label.
        for location, org in (('Halesworth Police Station (NonUniform Norfolk)', 'Norfolk Constabulary'),
                              ('Suffolk Constabulary PHQ (NonUniform Suffolk)', 'Suffolk Constabulary'),
                              ('Bethel Street (NonUniform Norfolk), Ipswich (NonUniform Suffolk)',
                               'Norfolk Constabulary and Suffolk Constabulary')):
            detail_html = ('<html><div id="vac_desc"><h1>Case Assistant</h1>%s%s%s</div>'
                           '<form class="apply-form" action="{BASE}{OID}/apply/en-GB">'
                           '<input type="submit" value="Apply"></form></html>'
                           % (field('Location', location), field('Salary range', '£27,114 - £27,639'),
                              field('Closing date', '31/12/2099, 17:00')))
            job = self._solr_scan('norfolkandsuffolk', '2492', 'Case Assistant', detail_html)
            self.assertEqual(job['org'], org, location)
            self.assertEqual(job['pay'], '£27,114 - £27,639')

    def test_apply_now_button_is_open_control(self):
        # Police Scotland labels the submit "Apply now" (live 11 Dec 2026).
        f = fixtures()
        f[URL1] = detail().replace('value="Apply"', 'value="Apply now"')
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(len(r['sources'][0]['jobs']), 1)

    def test_careers_event_is_junk(self):
        # Gwent board lists a "Careers in Policing Event" with a Register
        # control, not an Apply control (live 11 Dec 2026).
        self.assertIsNone(tal._classify('Careers in Policing Event - January 2027'))

    def test_board_location_fallback_and_forcewide_campaign(self):
        # Norfolk/Suffolk officer campaigns carry no Location field; the
        # board row location supplies place and force. Police Scotland
        # forcewide campaigns publish no location anywhere.
        detail_html = ('<html><div id="vac_desc"><h1>SUFFOLK PCEP (Police Constable Entry Programme)</h1>%s</div>'
                       '<form class="apply-form" action="{BASE}{OID}/apply/en-GB">'
                       '<input type="submit" value="Apply"></form></html>'
                       % field('Closing date', '31/12/2099, 17:00'))
        header = '<tr><td>Title</td><td>Location</td></tr>'
        tenant = tal.TENANTS['norfolkandsuffolk']
        base = 'https://norfolkandsuffolk.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/so/pm/6/pl/1/opp/'
        url = base + '2432-Role/en-GB'
        row_html = ('<tr class="search_res details_row" data-oppid="2432">'
                    '<td><a class="subject" href="%s">SUFFOLK PCEP (Police Constable Entry Programme)</a></td>'
                    '<td>Suffolk (Uniform Suffolk)</td></tr>' % url)
        board_html = ('<html><div id="results_list"><table class="solr_search_list">%s%s</table></div>'
                      '<span>End of search results</span></html>' % (header, row_html))
        f = {'https://norfolkandsuffolk.tal.net/robots.txt': ROBOTS, tenant.board: board_html,
             url: detail_html.replace('{BASE}', base).replace('{OID}', '2432')}
        r, _ = scan(f, tenants=['norfolkandsuffolk'])
        self.assertTrue(r['sources'][0]['success'], r)
        job = r['sources'][0]['jobs'][0]
        self.assertEqual((job['org'], job['place']), ('Suffolk Constabulary', 'Suffolk (Uniform Suffolk)'))
        self.assertEqual((job['ptype'], job['entry']), ('officer', 'new'))
        # No location anywhere -> Forcewide, tenant still succeeds.
        f = fixtures()
        f[URL1] = detail().replace(field('Location', 'Forcewide'), '')
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['sources'][0]['jobs'][0]['place'], 'Forcewide')

    def test_salary_and_salary_band_conflict_keeps_range(self):
        # Police Scotland: "Salary £34,750" plus "Salary band £34,750 to
        # £39,393" (live 11 Dec 2026).
        f = fixtures()
        f[URL1] = detail(salary='£34,750').replace(
            field('Rank', 'Constable'),
            field('Salary band', '£34,750 to £39,393') + field('Rank', 'Constable'))
        r, _ = scan(f)
        self.assertTrue(r['sources'][0]['success'], r)
        self.assertEqual(r['sources'][0]['jobs'][0]['pay'], '£34,750 to £39,393')

    def test_canonical_org_mapping(self):
        self.assertEqual(tal._canonical_org('Devon & Cornwall'), 'Devon & Cornwall Police')
        self.assertEqual(tal._canonical_org('Dorset'), 'Dorset Police')
        self.assertEqual(tal._canonical_org('Derbyshire Constabulary'), 'Derbyshire Constabulary')
        self.assertIsNone(tal._canonical_org('Somewhere'))
        self.assertIsNone(tal._canonical_org(''))
        self.assertIsNone(tal._canonical_org(None))


def posting(pid, title, location='Various', closing='Closing date: 31st December 2026 at 23:55 hours.', apply=True):
    """Minimal TAL postings advert, modelled on the live West Yorkshire
    Police transferee pages (verified 11 Dec 2026)."""
    submit = ('<form action="https://westyorkshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-3/brand-3/xf-abc/candidate/postings/%s/apply">'
              '<input type="submit" value="Apply"></form>' % pid) if apply else ''
    return ('<html><head><title>%s - West Yorkshire Police</title></head><body><h1>%s</h1>'
            '%s%s%s</body></html>') % (title, title, field('Location', location),
                                       field('Job Advert', title + ' ' + closing), submit)


def closed_posting(pid, title):
    return ('<html><body><h1>%s</h1>'
            '<p>This opportunity is closed to applications.</p></body></html>') % title


WYP = tal.TENANTS['westyorkshirepolice']
WYP_ROBOTS = 'https://westyorkshirepolice.tal.net/robots.txt'
WYP_POST = 'https://westyorkshirepolice.tal.net/vx/lang-en-GB/appcentre-3/candidate/postings/'
WYP_BOARD_OPP = 'https://westyorkshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/so/pm/6/pl/1/opp/'


def wyp_detail(title, oid, rank='Staff'):
    submit = ('<form class="apply-form" action="%s%s/apply/en-GB">'
              '<input type="submit" value="Apply"></form>' % (WYP_BOARD_OPP, oid))
    return ('<html><div id="vac_desc"><h1>%s</h1>%s%s%s%s</div>%s</html>'
            % (title, field('Location', 'Leeds'), field('Salary', '£30,000'),
               field('Rank', rank), field('Closing date', '31/12/2099, 23:55'), submit))


def wyp_fixtures():
    f = {WYP_ROBOTS: ROBOTS,
         WYP.board: board([row('8001', 'Police Staff Investigator', WYP_BOARD_OPP + '8001-Police-Staff-Investigator/en-GB'),
                           row('8002', 'Special Constable', WYP_BOARD_OPP + '8002-Special-Constable/en-GB')]),
         WYP_BOARD_OPP + '8001-Police-Staff-Investigator/en-GB': wyp_detail('Police Staff Investigator', '8001'),
         WYP_BOARD_OPP + '8002-Special-Constable/en-GB': wyp_detail('Special Constable', '8002', 'Special Constable'),
         WYP_POST + '3188': posting('3188', 'Transferees - Uniformed Officers (Q3)', 'Forcewide'),
         WYP_POST + '3189': posting('3189', 'Transferee - Detective Constable (Q3)'),
         WYP_POST + '3190': posting('3190', 'Transferee - Detective Sergeant (Q3)'),
         WYP_POST + '3191': posting('3191', 'Transferee - Detective Inspector (Q3)')}
    return f



class TalParallelTests(unittest.TestCase):
    """Host-group parallelism (Phase 3): tenants on different hosts scan
    concurrently with per-host pacing unchanged; tenants sharing a host
    (Welsh forces) stay sequential; order is preserved."""

    def test_parallel_host_groups_preserve_order_and_pacing(self):
        import threading
        import time as time_module
        calls = []
        lock = threading.Lock()

        class SlowSession(Session):
            def get(self, url, **kwargs):
                with lock:
                    calls.append(url)
                time_module.sleep(0.05)
                return super().get(url, **kwargs)

        def factory_for(tenant):
            board_url = tenant.board
            detail_url = ('https://%s/vx/lang-en-GB/mobile-0/appcentre-13/brand-3/'
                          'candidate/so/pm/6/pl/24/opp/111-Police-Constable-Transferee/en-GB'
                          % tenant.host)
            if tenant.layout == 'links':
                board_html = ('<html><a href="%s">Police Constable Transferee</a></html>'
                              % detail_url)
            else:
                board_html = board([row('111', 'Police Constable Transferee',
                                        detail_url)])
            mapping = {'https://%s/robots.txt' % tenant.host: ROBOTS,
                       board_url: board_html,
                       detail_url: detail().replace('asp.tal.net', tenant.host)}
            return SlowSession(mapping)

        tenants = ['asp', 'gloucestershireconstabulary', 'southwales', 'northwales']
        sessions = {key: factory_for(tal.TENANTS[key]) for key in tenants}
        # Welsh tenants share a host: each still gets its own session, but
        # the group runs sequentially, so total wall time must be well
        # under the fully-sequential 4 tenants x 3 requests x 0.05s.
        made = []

        def factory():
            # Sessions are handed out per tenant inside its host group;
            # identify the tenant by first request instead: return a
            # routing session that dispatches on host.
            class Routing:
                headers = {}

                def get(self, url, **kwargs):
                    for key in tenants:
                        if url in sessions[key].mapping:
                            return sessions[key].get(url, **kwargs)
                    raise OSError('unexpected URL ' + url)
            made.append(1)
            return Routing()

        start = time_module.monotonic()
        result = tal.run((), tenants=tenants, sleep=lambda _: None,
                         session_factory=factory, max_workers=8)
        elapsed = time_module.monotonic() - start
        self.assertEqual([s['id'] for s in result['sources']],
                         [tal.TENANTS[k].source for k in tenants])
        self.assertTrue(all(s['success'] for s in result['sources']), result)
        self.assertLess(elapsed, 0.45)  # sequential would be ~0.60s


if __name__ == '__main__':
    unittest.main()
