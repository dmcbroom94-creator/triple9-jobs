"""Octo adapter tests (City of London Police, Phase 4, 11 Dec 2026).

The live board returned [] on 11 Dec 2026, so fixtures follow the field
shape the force careers page script reads (Id, VacancyTitle,
AdvertisedLocation, ExpiryDate, AdvertisedSalary, AdvertisementText,
DisableApplicationFeature, ApplicationUrl) with the November 2026 ARV
transferee advert's title/location as the in-scope example.
"""
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    'octo', Path(__file__).resolve().parents[1] / 'collectors' / 'octo.py')
octo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(octo)

APPLY = 'https://cityoflondon-police.octo-firstclass.co.uk' \
        '/candidates/c/applicationform/jobpost/%s'


def listing(rows):
    return json.dumps([{'Id': i, 'VacancyTitle': t,
                        'AdvertisedLocation': 'Bishopsgate Police Station',
                        'ExpiryDate': '2099-12-16T12:00:00',
                        'AdvertisedSalary': 'See advert'} for i, t in rows])


def detail(vacancy_id, title, **overrides):
    payload = {'Id': vacancy_id, 'VacancyTitle': title,
               'AdvertisedLocation': 'Bishopsgate Police Station',
               'AdvertisedSalary': '£44,150 - £48,979',
               'ExpiryDate': '2099-12-16T12:00:00',
               'AdvertisementText': '<p>Substantive Police Constables '
                                    '(Transferees only).</p>',
               'DisableApplicationFeature': False,
               'ApplicationUrl': APPLY % vacancy_id,
               'Documents': []}
    payload.update(overrides)
    return json.dumps(payload)


class Response:
    def __init__(self, body, status=200):
        self.text = body
        self.content = body.encode()
        self.status_code = status
        self.headers = {'Content-Type': 'application/json'}


class Session:
    """Routes by URL substring; robots.txt 404 like the real API host.
    Any fetch of the apply host (robots Disallow: /) fails the test."""

    def __init__(self, routes):
        self.routes, self.calls, self.headers = routes, [], {}

    def get(self, url, **kwargs):
        self.calls.append(url)
        assert 'octo-firstclass' not in url, 'apply host must never be fetched'
        if url.endswith('/robots.txt'):
            return Response('not found', 404)
        for needle, body in self.routes:
            if needle in url:
                return body if isinstance(body, Response) else Response(body)
        raise OSError('unexpected fixture URL: ' + url)


def run(routes, existing=()):
    session = Session(routes)
    result = octo.run(existing_jobs=list(existing), session=session,
                      sleep=lambda seconds: None)
    return result, session


class OctoTests(unittest.TestCase):
    def test_empty_board_succeeds_and_closes_absent(self):
        result, _ = run([('GetVacancies', '[]')],
                        existing=[APPLY % 12345])
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(source['id'], 'cityoflondon_octo')
        self.assertEqual(source['jobs'], [])
        self.assertEqual(result['closed_urls'], [APPLY % 12345])

    def test_officer_and_staff_adverts_collected(self):
        rows = [(9001, 'Police Constable - ARV - TFG (External Only)'),
                (9002, 'Finance Assistant')]
        result, session = run([
            ('GetVacancies', listing(rows)),
            ('vacancyid=9001', detail(9001, rows[0][1])),
            ('vacancyid=9002', detail(9002, rows[1][1])),
        ])
        source = result['sources'][0]
        self.assertTrue(source['success'], source)
        self.assertEqual(len(source['jobs']), 2)
        self.assertEqual(source['jobs'][1]['ptype'], 'staff')
        job = source['jobs'][0]
        self.assertEqual(job['cat'], 'police')
        self.assertEqual(job['ptype'], 'officer')
        self.assertEqual(job['org'], 'City of London Police')
        self.assertEqual(job['region'], 'lon')
        self.assertEqual(job['place'], 'Bishopsgate Police Station')
        self.assertEqual(job['pay'], '£44,150 - £48,979')
        self.assertEqual(job['closes'], 'Closes 16 Dec 2099')
        self.assertEqual(job['url'], APPLY % 9001)
        self.assertEqual(job['source'], 'cityoflondon_octo')
        self.assertEqual(job['sourceJobId'], '9001')
        self.assertTrue(any('vacancyid=9002' in c for c in session.calls))

    def test_disabled_applications_not_open(self):
        title = 'Police Constable - Support Group'
        result, _ = run([
            ('GetVacancies', listing([(9003, title)])),
            ('vacancyid=9003', detail(9003, title,
                                      DisableApplicationFeature=True)),
        ])
        self.assertTrue(result['sources'][0]['success'])
        self.assertEqual(result['sources'][0]['jobs'], [])

    def test_past_expiry_not_open(self):
        title = 'Police Constable - Support Group'
        result, _ = run([
            ('GetVacancies', listing([(9004, title)])),
            ('vacancyid=9004', detail(9004, title,
                                      ExpiryDate='2020-01-01T12:00:00')),
        ])
        self.assertTrue(result['sources'][0]['success'])
        self.assertEqual(result['sources'][0]['jobs'], [])

    def test_detail_identity_mismatch_fails_source(self):
        title = 'Police Constable - Support Group'
        result, _ = run([
            ('GetVacancies', listing([(9005, title)])),
            ('vacancyid=9005', detail(9999, title)),
        ], existing=[APPLY % 9005])
        source = result['sources'][0]
        self.assertFalse(source['success'])
        self.assertEqual(source['jobs'], [])
        self.assertEqual(result['closed_urls'], [])

    def test_foreign_application_url_fails_source(self):
        title = 'Police Constable - Support Group'
        result, _ = run([
            ('GetVacancies', listing([(9006, title)])),
            ('vacancyid=9006', detail(
                9006, title,
                ApplicationUrl='https://evil.example/candidates/c/'
                               'applicationform/jobpost/9006')),
        ])
        self.assertFalse(result['sources'][0]['success'])

    def test_malformed_listing_fails_source(self):
        result, _ = run([('GetVacancies', '"Content not found."')])
        self.assertFalse(result['sources'][0]['success'])
        self.assertEqual(result['closed_urls'], [])


if __name__ == '__main__':
    unittest.main()
