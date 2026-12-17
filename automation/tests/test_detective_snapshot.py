import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

AUTOMATION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUTOMATION))


def load(name):
    spec = importlib.util.spec_from_file_location(name, AUTOMATION / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


refresh = load("refresh_detective_snapshot")
runner = load("runner")

TODAY = date(2026, 12, 17)


def job(title, **kw):
    base = {"cat": "police", "ptype": "officer", "title": title,
            "org": "Example Police", "place": "Forcewide", "pay": "See advert",
            "closes": "Open – see advert",
            "url": "https://example.invalid/" + title.replace(" ", "-")}
    base.update(kw)
    return base


FEED = {"updated": "17 Dec 2026", "jobs": [
    job("Detective Constable Entry Programme (DCEP)", closes="Closes 4 Jan 2027"),
    job("Detective Constable Degree Holder Entry Programme (DCDHEP)",
        org="Staffordshire Police", source="staffordshirepolice_oleeo",
        sourceJobId="3221", closes="Closes 11 Dec 2027"),
    job("Transferee - Detective Sergeant", closes="Closes 31 Dec 2026"),
    job("Transferee Detective Inspector", closes="Closes 31 Dec 2026"),
    job("Police Staff Investigator (PSI) - PIP level 2 - Permanent contract",
        ptype="staff", closes="Closes 1 Feb 2027"),
    job("Digital Forensic Investigator", ptype="staff",
        closes="Closes 18 Dec 2026"),
    job("Transferee - Detective Constable", closes="Closes 31 Dec 2026"),
    job("Detective Constable Entry Programme (DCEP)",
        closes="Closes 1 Dec 2026"),
]}


class ClassifyTests(unittest.TestCase):
    def test_classification(self):
        direct, staff, trans = refresh.classify(FEED["jobs"], TODAY)
        # Expired DCEP excluded; Staffordshire DCDHEP still classified here
        # (runner known-closed exclusion removes it from the feed itself).
        self.assertEqual(len(direct), 2)
        self.assertEqual(len(staff), 1)  # forensic investigator excluded
        self.assertEqual(len(trans), 1)

    def test_rank_counts_honest_gaps(self):
        region = refresh.ranks_region(FEED, TODAY)
        self.assertIn("Detective Chief Inspector (DCI)", region)
        self.assertIn("none currently advertised", region)

    def test_known_closed(self):
        staffordshire = FEED["jobs"][1]
        self.assertTrue(runner.known_closed(staffordshire))
        self.assertFalse(runner.known_closed(FEED["jobs"][0]))


class RefreshFileTests(unittest.TestCase):
    def test_refresh_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            feed = tmp / "feed.json"
            feed.write_text(json.dumps(FEED))
            detective = tmp / "detective.html"
            detective.write_text(
                "<!-- t9-detective-vacancies:start -->old"
                "<!-- t9-detective-vacancies:end -->"
                "<!-- t9-detective-ranks:start -->old"
                "<!-- t9-detective-ranks:end -->")
            joining = tmp / "joining.html"
            joining.write_text(
                "<!-- t9-joining-detective-vacancies:start -->old"
                "<!-- t9-joining-detective-vacancies:end -->")
            sitemap = tmp / "sitemap.xml"
            sitemap.write_text(
                "<url><loc>https://triple9careers.co.uk/how-to-become-a-detective/</loc>"
                "<lastmod>2025-01-01</lastmod></url>"
                "<url><loc>https://triple9careers.co.uk/how-to-join-the-police/</loc>"
                "<lastmod>2025-01-01</lastmod></url>")
            argv = ["--feed", str(feed), "--detective", str(detective),
                    "--joining", str(joining), "--sitemap", str(sitemap),
                    "--today", "2026-12-17"]
            self.assertEqual(refresh.main(argv), 0)
            first = detective.read_text()
            self.assertIn("dp-job", first)
            self.assertIn("2026-12-17", sitemap.read_text())
            self.assertEqual(refresh.main(argv), 0)
            self.assertEqual(detective.read_text(), first)


if __name__ == "__main__":
    unittest.main()
