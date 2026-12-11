"""Oracle HCM adapter tests. Fixtures are trimmed from the real West
Midlands / South Yorkshire / CNC JSON payloads fetched live 11 Dec 2026
(same hosts, sites, IDs and titles; descriptions shortened)."""
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    'oracle', Path(__file__).resolve().parents[1] / 'collectors' / 'oracle.py')
oracle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(oracle)

WMP = 'ecwz.fa.em3.oraclecloud.com'
SYP = 'fa-exru-saasfaukgovprod1.fa.ocs.oraclecloud.com'
CNC = 'fa-euhj-saasfaukgovprod1.fa.ocs.oraclecloud.com'


def sites(*names):
    return json.dumps({'items': [{'SiteName': n, 'SiteNumber': 'CX_1'} for n in names]})


def listing(site, rows):
    return json.dumps({'items': [{
        'SiteNumber': site, 'TotalJobsCount': len(rows),
        'requisitionList': [{'Id': i, 'Title': t, 'PrimaryLocation': p,
                             'PostedDate': '2026-12-01'} for i, t, p in rows]}]})


def detail(job_id, title, place, end, description):
    return json.dumps({'items': [{
        'Id': job_id, 'Title': title, 'PrimaryLocation': place,
        'ExternalPostedEndDate': end,
        'ExternalDescriptionStr': '<p>%s</p>' % description}]})


class Response:
    def __init__(self, body, status=200):
        self.text = body
        self.content = body.encode()
        self.status_code = status
        self.headers = {'Content-Type': 'application/json'}


class Session:
    """Routes by URL substring; robots.txt 404 like the real Oracle hosts."""

    def __init__(self, routes):
        self.routes, self.calls, self.headers = routes, [], {}

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url.endswith('/robots.txt'):
            return Response('not found', 404)
        for needle, body in self.routes:
            if needle in url:
                return body if isinstance(body, Response) else Response(body)
        raise OSError('unexpected fixture URL: ' + url)


def wmp_routes():
    rows = [('2643', 'Police Constable Entry Programme (PCEP)',
             'West Midlands, United Kingdom'),
            ('2729', 'Call Handling & Dispatch',
             'Birmingham, West Midlands, United Kingdom'),
            ('2699', 'Chief Inspector to Superintendent Promotion Process',
             'United Kingdom')]
    return [
        ('recruitingCESites', sites('West Midlands Police', 'Candidate Experience site')),
        ('recruitingCEJobRequisitions', listing('WMP', rows)),
        ('Id="2643"', detail('2643', rows[0][1], rows[0][2], None,
                             'Starting salary: £32,256, rising annually up to '
                             '£52,014 within seven years.')),
        ('Id="2729"', detail('2729', rows[1][1], rows[1][2],
                             '2099-01-02T23:55:00+00:00',
                             'Salary: £28,914 - £32,613 plus shift allowance.')),
    ]


class OracleTests(unittest.TestCase):
    def scan(self, routes, existing=(), tenants=('westmidlands',)):
        session = Session(routes)
        return oracle.run(existing, tenants=tenants, session=session,
                          sleep=lambda _: None), session

    def test_west_midlands_officer_control_and_promotion_excluded(self):
        result, _ = self.scan(wmp_routes())
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(source['id'], 'westmidlands_oracle')
        jobs = {j['sourceJobId']: j for j in source['jobs']}
        self.assertEqual(set(jobs), {'2643', '2729'})
        pcep = jobs['2643']
        self.assertEqual((pcep['cat'], pcep['ptype'], pcep['entry']),
                         ('police', 'officer', 'new'))
        self.assertEqual(pcep['org'], 'West Midlands Police')
        self.assertEqual(pcep['region'], 'mid')
        self.assertEqual(pcep['place'], 'West Midlands')
        self.assertEqual(pcep['pay'], '£32,256 - £52,014')
        self.assertEqual(pcep['closes'], 'Open – see advert')
        self.assertEqual(pcep['url'],
                         'https://%s/hcmUI/CandidateExperience/en/sites/WMP/job/2643' % WMP)
        call = jobs['2729']
        self.assertEqual(call['cat'], 'control')
        self.assertEqual(call['closes'], 'Closes 2 Jan 2099')
        self.assertEqual(call['pay'], '£28,914 - £32,613')
        json.dumps(result)

    def test_wrong_site_echo_fails_closed(self):
        routes = wmp_routes()
        routes[1] = ('recruitingCEJobRequisitions',
                     listing('CX', [('1', 'Police Constable', 'Elsewhere')]))
        result, _ = self.scan(routes)
        self.assertFalse(result['sources'][0]['success'])
        self.assertEqual(result['sources'][0]['jobs'], [])

    def test_site_name_validation(self):
        routes = wmp_routes()
        routes[0] = ('recruitingCESites', sites('Some Other Force'))
        result, _ = self.scan(routes)
        self.assertFalse(result['sources'][0]['success'])
        self.assertIn('site validation', result['sources'][0]['error'])

    def test_south_yorkshire_prose_closing_and_closure_absence(self):
        title = 'Constable/Sergeant/Inspector/Chief Inspector Transferee & Rejoiners'
        routes = [
            ('recruitingCESites', sites('South Yorkshire Police')),
            ('recruitingCEJobRequisitions',
             listing('CX_1', [('10754', title, 'South Yorkshire, United Kingdom')])),
            ('Id="10754"', detail('10754', title, 'South Yorkshire, United Kingdom',
                                  None,
                                  'South Yorkshire Police. Closing date: '
                                  '31st December 2099')),
        ]
        old = ('https://%s/hcmUI/CandidateExperience/en/sites/CX_1/job/11152' % SYP)
        result, _ = self.scan(routes, existing=[old], tenants=('southyorkshire',))
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(source['jobs'][0]['closes'], 'Closes 31 Dec 2099')
        self.assertEqual(source['jobs'][0]['org'], 'South Yorkshire Police')
        self.assertEqual(result['closed_urls'], [old])

    def test_cnc_two_sites_variant_collapse_and_empty_ok(self):
        afo = 'Police Constable - Authorised Firearms Officer (Sellafield)'
        officer = listing('CX_1001', [('501', afo, 'Sellafield, United Kingdom'),
                                      ('502', afo, 'Sellafield, United Kingdom')])
        staff = listing('CX_1', [])
        routes = [
            ('recruitingCESites', sites('CNC Police Staff', 'CNC Police Officer')),
            ('siteNumber=CX_1001,limit', officer),
            ('siteNumber=CX_1,limit', staff),
            ('Id="501"', detail('501', afo, 'Sellafield, United Kingdom', None,
                                'Civil Nuclear Constabulary. Salary: £31,164.')),
            ('Id="502"', detail('502', afo, 'Sellafield, United Kingdom', None,
                                'Civil Nuclear Constabulary. Salary: £31,164.')),
        ]
        result, _ = self.scan(routes, tenants=('cnc',))
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(len(source['jobs']), 1)  # variant duplicate collapsed
        self.assertEqual(source['jobs'][0]['org'], 'Civil Nuclear Constabulary')
        self.assertEqual(source['jobs'][0]['place'], 'Sellafield')


if __name__ == '__main__':
    unittest.main()
