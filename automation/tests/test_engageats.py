"""EngageATS adapter tests. Fixtures are trimmed from the real Cleveland /
North Yorkshire listing and detail pages fetched live 11 Dec 2026 (same
markup, titles, vacancy IDs and tenant codes; prose shortened)."""
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    'engageats', Path(__file__).resolve().parents[1] / 'collectors' / 'engageats.py')
engageats = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(engageats)

ROBOTS = '\ufeffUser-agent: *\r\nDisallow: /*.axd\r\n'
CLE = engageats.TENANTS['cleveland']
NY = engageats.TENANTS['northyorkshire']
PCEP_URL = ('https://clevelandpolice.engageats.co.uk/Vacancies/W/2057/0/477442/19486/'
            'new-police-constable-entry-programme-pcep-december-2026')
REJOINER_URL = ('https://clevelandpolice.engageats.co.uk/Vacancies/W/6136/0/462273/19486/'
                'rejoiner-police-constable-2026')
DCC_URL = ('https://northyorkshirepolice.engageats.co.uk/Vacancies/W/7239/0/477949/21992/'
           'deputy-chief-constable')
RETURNER_URL = ('https://northyorkshirepolice.engageats.co.uk/Vacancies/W/4717/0/458957/21992/'
                'police-returner-scheme-nyp-officers-only')


def row(title, url, vacancy_id, code, closes):
    return ('<div class="row ats-gray-panel"><div class="row p-3">'
            '<div class="col-12 col-lg-9 pb-2"><div class="ats-heading-font">%s</div></div>'
            '<div class="col-12 col-md-9 pb-2"><div class="ats-normal-font">'
            '<span class="font-weight-bold">Closing Date: </span>%s</div></div>'
            '<div class="col-12 pb-2 pt-2 vacancy-btn">'
            '<button id="btn-apply-now-%s" class="btn btn-primary btn-search-results-apply" '
            'data-param1="VacancyId=%s&amp;LocationId=%s&amp;UseInternal=False">Apply now</button>'
            '<button id="btn-view-job-%s" class="btn btn-search-results-view" '
            'data-param1="%s">View job</button></div></div></div>'
            % (title, closes, vacancy_id, vacancy_id, code, vacancy_id, url))


def listing(rows, total, page=1, pages=1):
    return ('<html><body><span class="pl-3">%d Job openings</span>%s'
            '<p class="d-flex justify-content-center">Page %d of %d</p></body></html>'
            % (total, ''.join(rows), page, pages))


def detail(title, vacancy_id, code, closes, meta, prose):
    return ('<html><head><meta name="description" content="%s" /></head><body>'
            '<div class="col-12 ats-heading-font pb-3">%s</div>'
            '<div class="ats-subheading-font"><span class="font-weight-bold">'
            'Closing date: </span>%s</div>'
            '<button class="btn btn-primary apply-application-btn" '
            'data-vacancyapplyurl="https://example.invalid/apply">Apply now</button>'
            '<button id="btn-save-vacancy" data-locationid="%s" data-vacancyid="%s">Save</button>'
            '<p>%s</p></body></html>'
            % (meta, title, closes, code, vacancy_id, prose))


class Response:
    def __init__(self, body, status=200):
        self.text = body
        self.content = body.encode()
        self.status_code = status
        self.headers = {'Content-Type': 'text/html; charset=utf-8'}


class Session:
    def __init__(self, mapping):
        self.mapping, self.calls, self.headers = mapping, [], {}

    def get(self, url, **kwargs):
        self.calls.append(('GET', url))
        value = self.mapping.get(url)
        if value is None:
            raise OSError('unexpected fixture URL: ' + url)
        return value if isinstance(value, Response) else Response(value)

    def post(self, url, data=None, **kwargs):
        self.calls.append(('POST', url, data))
        value = self.mapping.get(url)
        if value is None:
            raise OSError('unexpected fixture URL: ' + url)
        return value if isinstance(value, Response) else Response(value)


def cleveland_fixtures():
    rows = [
        row('NEW Police Constable Entry Programme (PCEP) December 2026',
            PCEP_URL, '477442', '19486', '31/12/2099'),
        row('Rejoiner Police Constable 2026', REJOINER_URL, '462273', '19486', 'Ongoing'),
        row('Deputy Chief Constable Familiarisation Event',
            'https://clevelandpolice.engageats.co.uk/Vacancies/W/1/0/111/19486/event',
            '111', '19486', '31/12/2099'),
    ]
    return {
        'https://clevelandpolice.engageats.co.uk/robots.txt': ROBOTS,
        'https://clevelandpolice.engageats.co.uk/V2/Vacancy': listing(rows, 3),
        PCEP_URL: detail(
            'NEW Police Constable Entry Programme (PCEP) December 2026',
            '477442', '19486', '31/12/2099',
            'Vacancy Type : Police Officer - New Recruit   Locations : Forcewide   '
            'Contract Type : Permanent   Hours : Full Time   ,',
            'With a starting salary of £32,256 plus benefits.'),
        REJOINER_URL: detail(
            'Rejoiner Police Constable 2026', '462273', '19486', 'Ongoing',
            'Locations : Forcewide   Salary Range : £32,256 - £52,014   ,',
            'Rejoin Cleveland Police as a Police Constable.'),
    }


class EngageAtsTests(unittest.TestCase):
    def scan(self, mapping, existing=(), tenants=('cleveland',)):
        session = Session(mapping)
        return engageats.run(existing, tenants=tenants, session=session,
                             sleep=lambda _: None), session

    def test_cleveland_listing_detail_and_ongoing(self):
        result, session = self.scan(cleveland_fixtures())
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(source['id'], 'cleveland_engageats')
        jobs = {j['sourceJobId']: j for j in source['jobs']}
        self.assertEqual(set(jobs), {'477442', '462273'})  # event junk excluded
        pcep = jobs['477442']
        self.assertEqual((pcep['cat'], pcep['ptype'], pcep['entry']),
                         ('police', 'officer', 'new'))
        self.assertEqual(pcep['org'], 'Cleveland Police')
        self.assertEqual(pcep['region'], 'ne')
        self.assertEqual(pcep['place'], 'Forcewide')
        self.assertEqual(pcep['pay'], '£32,256')
        self.assertEqual(pcep['closes'], 'Closes 31 Dec 2099')
        self.assertEqual(jobs['462273']['closes'], 'Open – see advert')
        self.assertEqual(jobs['462273']['pay'], '£32,256 - £52,014')
        json.dumps(result)

    def test_closure_is_listing_absence_not_detail_page(self):
        old = ('https://clevelandpolice.engageats.co.uk/Vacancies/W/4717/0/476520/19486/'
               'transferee-police-constable-detective-constable-november-2026')
        result, session = self.scan(cleveland_fixtures(), existing=[old, PCEP_URL])
        self.assertTrue(result['sources'][0]['success'], result)
        self.assertEqual(result['closed_urls'], [old])
        self.assertNotIn(old, [c[1] for c in session.calls])  # never fetched

    def test_pagination_post_and_internal_only_excluded(self):
        page1 = [row('Deputy Chief Constable', DCC_URL, '477949', '21992', '11/01/2099')]
        page2 = [row('Police Returner Scheme (NYP Officers ONLY)', RETURNER_URL,
                     '458957', '21992', 'Ongoing')]
        mapping = {
            'https://northyorkshirepolice.engageats.co.uk/robots.txt': ROBOTS,
            'https://northyorkshirepolice.engageats.co.uk/V2/Vacancy':
                listing(page1, 2, page=1, pages=2),
            'https://northyorkshirepolice.engageats.co.uk/V2/Vacancy/ApplySearchFilter':
                json.dumps({'searchControl': '', 'searchResults':
                            listing(page2, 2, page=2, pages=2)}),
            DCC_URL: detail('Deputy Chief Constable', '477949', '21992', '11/01/2099',
                            'Role Category : Police Officer   Location : Forcewide   '
                            'Salary Range : Dependent on Rank   ,',
                            'Deputy Chief Constable, North Yorkshire Police.'),
        }
        result, session = self.scan(mapping, tenants=('northyorkshire',))
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual([j['title'] for j in source['jobs']], ['Deputy Chief Constable'])
        self.assertEqual(source['jobs'][0]['org'], 'North Yorkshire Police')
        self.assertEqual(source['jobs'][0]['pay'], 'See advert')
        posts = [c for c in session.calls if c[0] == 'POST']
        self.assertEqual(posts[0][2]['searchControlViewModel[PageNo]'], '2')

    def test_incomplete_listing_fails_closed(self):
        mapping = cleveland_fixtures()
        mapping['https://clevelandpolice.engageats.co.uk/V2/Vacancy'] = listing(
            [row('Rejoiner Police Constable 2026', REJOINER_URL, '462273', '19486',
                 'Ongoing')], total=10)
        result, _ = self.scan(mapping)
        self.assertFalse(result['sources'][0]['success'])
        self.assertEqual(result['sources'][0]['jobs'], [])
        self.assertEqual(result['closed_urls'], [])

    def test_wrong_tenant_code_rejected(self):
        mapping = cleveland_fixtures()
        bad = PCEP_URL.replace('/19486/', '/21992/')
        mapping['https://clevelandpolice.engageats.co.uk/V2/Vacancy'] = listing(
            [row('NEW Police Constable Entry Programme (PCEP) December 2026',
                 bad, '477442', '21992', '31/12/2099')], total=1)
        result, _ = self.scan(mapping)
        self.assertFalse(result['sources'][0]['success'])

    def test_past_closing_date_not_published(self):
        mapping = cleveland_fixtures()
        mapping['https://clevelandpolice.engageats.co.uk/V2/Vacancy'] = listing(
            [row('NEW Police Constable Entry Programme (PCEP) December 2026',
                 PCEP_URL, '477442', '19486', '01/01/2020')], total=1)
        mapping[PCEP_URL] = detail(
            'NEW Police Constable Entry Programme (PCEP) December 2026',
            '477442', '19486', '01/01/2020', 'Locations : Forcewide   ,', 'x')
        result, _ = self.scan(mapping)
        self.assertTrue(result['sources'][0]['success'], result)
        self.assertEqual(result['sources'][0]['jobs'], [])


if __name__ == '__main__':
    unittest.main()
