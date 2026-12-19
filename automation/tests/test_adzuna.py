"""Offline tests; no live requests and no real credentials.
Run: python -m unittest discover -s tests -p 'test_adzuna.py'."""
import datetime as dt
import json
import unittest

from collectors import adzuna

NOW = dt.datetime(2026, 12, 7, 12, 0, tzinfo=dt.timezone.utc)
APP_ID, APP_KEY = "test-app-id", "test-app-key"


def ad(ident, title="Security Officer", company="Guarding Ltd",
       place="Leeds, West Yorkshire", low=26000, high=30000, predicted="0",
       created="2026-12-06T09:00:00Z", url=None):
    return {
        "id": str(ident), "title": title,
        "company": {"display_name": company},
        "location": {"display_name": place},
        "salary_min": low, "salary_max": high,
        "salary_is_predicted": predicted, "created": created,
        "redirect_url": url or "https://www.adzuna.co.uk/jobs/land/ad/{}".format(ident),
        "description": "Guarding duties.",
    }


def payload(*ads):
    return json.dumps({"count": len(ads), "results": list(ads)}).encode()


class FakeHTTP:
    def __init__(self, responses):
        self.responses = responses  # list of bytes, one per search in order
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        assert "app_id=" + APP_ID in url and "app_key=" + APP_KEY in url
        assert url.startswith("https://api.adzuna.com/v1/api/jobs/gb/search/")
        if not self.responses:
            raise adzuna.SourceError("fixture exhausted")
        return self.responses.pop(0)


class AdzunaAdapterTest(unittest.TestCase):
    def run_fake(self, responses, **kwargs):
        responses = list(responses)
        responses += [payload()] * max(0, len(adzuna.SEARCHES) - len(responses))
        return adzuna.run(fetch=FakeHTTP(responses), app_id=APP_ID,
                           app_key=APP_KEY, now=NOW, **kwargs)

    def test_no_credentials_makes_no_request(self):
        f = FakeHTTP([])
        result = adzuna.run(fetch=f)
        self.assertEqual(f.calls, [])
        self.assertEqual(len(result["sources"]), 1)
        self.assertFalse(result["sources"][0]["success"])
        self.assertIn("credentials", result["sources"][0]["error"])
        self.assertEqual(result["closed_urls"], [])

    def test_security_officer_maps_to_civilian_security(self):
        result = self.run_fake([payload(ad(1), ad(2, title="HGV Driver"))] + [payload()] * 10)
        sources = {s["id"]: s for s in result["sources"]}
        self.assertTrue(sources["adzuna_security-officer"]["success"])
        jobs = sources["adzuna_security-officer"]["jobs"]
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["cat"], "civilian")
        self.assertEqual(job["areas"], ["security"])
        self.assertEqual(job["title"], "Security Officer")
        self.assertEqual(job["org"], "Guarding Ltd")
        self.assertEqual(job["pay"], "£26,000 to £30,000 a year")
        self.assertEqual(job["closes"], "See advert")
        self.assertEqual(job["region"], "uk")
        self.assertEqual(job["sourceJobId"], "1")
        self.assertEqual(job["url"], "https://www.adzuna.co.uk/jobs/land/ad/1")
        # The HGV Driver ad does not match the security search's title filter.
        self.assertEqual(sources["adzuna_hgv-driver"]["jobs"], [])

    def test_predicted_salary_is_never_published_as_pay(self):
        result = self.run_fake([payload(ad(1, predicted="1"))] + [payload()] * 10)
        job = result["sources"][0]["jobs"][0]
        self.assertEqual(job["pay"], "See advert")

    def test_old_adverts_are_excluded(self):
        result = self.run_fake([payload(ad(1, created="2026-11-01T09:00:00Z"))] + [payload()] * 10)
        self.assertEqual(result["sources"][0]["jobs"], [])

    def test_bad_redirect_host_fails_the_source_but_keeps_good_jobs(self):
        good = ad(1)
        bad = ad(2, url="https://evil.example/jobs/land/ad/2")
        result = self.run_fake([payload(good, bad)] + [payload()] * 10)
        src = result["sources"][0]
        self.assertFalse(src["success"])
        self.assertIn("2", src["error"])
        self.assertEqual([j["sourceJobId"] for j in src["jobs"]], ["1"])

    def test_duplicate_ad_across_searches_is_kept_once(self):
        dup = ad(1, title="Control Room Dispatcher")
        result = self.run_fake([payload()] * 2 + [payload(dup), payload(dup)] + [payload()] * 2)
        ids = [j["sourceJobId"] for s in result["sources"] for j in s["jobs"]]
        self.assertEqual(ids, ["1"])

    def test_excluded_titles_never_match(self):
        for title in ("Security Manager", "Security Officer - Talent Pool",
                      "Volunteer Security Officer", "HGV Driver Manager",
                      "Apprentice Security Officer"):
            with self.subTest(title=title):
                result = self.run_fake([payload(ad(1, title=title))] + [payload()] * 10)
                self.assertEqual(result["sources"][0]["jobs"], [])

    def test_paramedic_searches_map_to_ambulance_medical(self):
        # The five paramedic searches added 7 Dec 2026 (owner-approved).
        result = self.run_fake([payload()] * 6 + [
            payload(ad(1, title="Paramedic")),
            payload(ad(2, title="Event Paramedic")),
            payload(ad(3, title="Student Paramedic")),
            payload(ad(4, title="Ambulance Care Assistant")),
            payload(ad(5, title="Emergency Care Assistant")),
        ])
        sources = {s["id"]: s for s in result["sources"]}
        for slug in ("paramedic", "event-paramedic", "student-paramedic",
                     "ambulance-care-assistant", "emergency-care-assistant"):
            self.assertTrue(sources["adzuna_" + slug]["success"])
        jobs = [j for s in result["sources"] for j in s["jobs"]]
        self.assertEqual(len(jobs), 5)
        self.assertTrue(all(j["cat"] == "ambulance"
                            and j["areas"] == ["medical"] for j in jobs))

    def test_paramedic_apprentice_is_not_excluded(self):
        # Depends on the _EXCLUDE carve-out: the shared "apprentice"
        # exclusion must not drop trainee paramedic posts.
        result = self.run_fake(
            [payload()] * 8
            + [payload(ad(1, title="Paramedic Apprentice"))]
            + [payload()] * 2)
        jobs = [j for s in result["sources"] for j in s["jobs"]]
        self.assertEqual([j["title"] for j in jobs], ["Paramedic Apprentice"])

    def test_network_rail_civilian_searches_are_employer_exact(self):
        # Network Rail civilian roles only: exact employer, civilian cat,
        # transport area. British Transport Police / agency lookalikes and
        # non-Network-Rail signallers must never be emitted by these searches.
        result = self.run_fake([payload()] * 11 + [
            payload(ad(1, title="Signaller", company="Network Rail"),
                    ad(2, title="Signaller", company="British Transport Police"),
                    ad(3, title="Trainee Signaller", company="Network Rail Limited")),
            payload(ad(4, title="Incident Controller", company="Network Rail")),
            payload(ad(5, title="Customer Service Assistant",
                       company="Network Rail")),
            payload(ad(6, title="Security Officer", company="Network Rail")),
        ])
        sources = {s["id"]: s for s in result["sources"]}
        for slug in ("network-rail-signaller", "network-rail-operations",
                     "network-rail-station-maintenance",
                     "network-rail-security-safety"):
            self.assertTrue(sources["adzuna_" + slug]["success"], slug)
        jobs = [j for s in result["sources"] for j in s["jobs"]]
        self.assertEqual([j["sourceJobId"] for j in jobs],
                         ["1", "3", "4", "5", "6"])
        self.assertTrue(all(j["cat"] == "civilian" for j in jobs))
        self.assertTrue(all("transport" in j["areas"] for j in jobs))
        self.assertTrue(all(j["org"].startswith("Network Rail") for j in jobs))

    def test_malformed_response_fails_closed(self):
        result = self.run_fake([b"not json"] + [payload()] * 10)
        src = result["sources"][0]
        self.assertFalse(src["success"])
        self.assertEqual(src["jobs"], [])
        self.assertTrue(src["error"])

    def test_http_error_does_not_leak_the_request_url(self):
        import urllib.error
        from unittest import mock
        keyed_url = ("https://api.adzuna.com/v1/api/jobs/gb/search/1"
                     "?app_id=" + APP_ID + "&app_key=" + APP_KEY)
        error = urllib.error.HTTPError(keyed_url, 401, "Unauthorized", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            http = adzuna.HTTP(APP_ID, APP_KEY)
            with self.assertRaises(adzuna.SourceError) as ctx:
                http(keyed_url)
        self.assertNotIn(APP_KEY, str(ctx.exception))
        self.assertNotIn(APP_ID, str(ctx.exception))
        self.assertNotIn("app_key", str(ctx.exception))

    def test_dry_run_without_credentials_reports_and_fails(self):
        import os
        from unittest import mock
        env = {k: v for k, v in os.environ.items() if k not in ("ADZUNA_APP_ID", "ADZUNA_APP_KEY")}
        with mock.patch.dict(os.environ, env, clear=True):
            result = adzuna.run()
        self.assertFalse(result["sources"][0]["success"])


class AdzunaRunnerTest(unittest.TestCase):
    def test_merge_accepts_adzuna_civilian_job(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "triple9_runner", Path(__file__).resolve().parents[1] / "runner.py")
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        now = dt.datetime(2026, 12, 7, 12, 0, tzinfo=dt.timezone.utc)
        base = {"updated": "01 Dec 2026", "jobs": []}
        job = {"cat": "civilian", "title": "Security Officer", "org": "Guarding Ltd",
               "place": "Leeds", "pay": "£26,000 to £30,000 a year",
               "closes": "See advert",
               "url": "https://www.adzuna.co.uk/jobs/land/ad/129698749",
               "region": "uk", "source": "adzuna_security-officer",
               "sourceJobId": "129698749", "lastCheckedAt": "2026-12-07T11:00:00Z",
               "areas": ["security"]}
        results = {"adzuna": {"sources": [{"id": "adzuna_security-officer",
                                            "success": True, "jobs": [job], "error": ""}],
                             "closed_urls": []},
                   "tal": {"sources": [{"id": "tal", "success": True, "jobs": [], "error": ""}],
                           "closed_urls": []},
                   "nhs": {"sources": [{"id": "nhs_jobs_C9335", "success": True, "jobs": [], "error": ""}],
                           "closed_urls": []},
                   "btp": {"sources": [{"id": "btp", "success": True, "jobs": [], "error": ""}],
                           "closed_urls": []},
                   "moj": {"sources": [{"id": "moj", "success": True, "jobs": [], "error": ""}],
                           "closed_urls": []}}
        out, stats = runner.merge_feed(base, results, now)
        self.assertEqual(stats["added"], 1)
        self.assertEqual(out["jobs"][0]["areas"], ["security"])
        self.assertEqual(out["jobs"][0]["source"], "adzuna_security-officer")


if __name__ == "__main__":
    unittest.main()
