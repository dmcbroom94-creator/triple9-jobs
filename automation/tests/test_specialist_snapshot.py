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


refresh = load("refresh_specialist_snapshot")

TODAY = date(2026, 12, 18)


def job(title, **kw):
    base = {"cat": "police", "ptype": "officer", "title": title,
            "org": "Example Police", "place": "Forcewide", "pay": "See advert",
            "closes": "Open – see advert",
            "url": "https://example.invalid/" + title.replace(" ", "-")}
    base.update(kw)
    return base


FEED = {"updated": "18 Dec 2026", "jobs": [
    job("Transferee – Armed Response Vehicle Officer",
        closes="Closes 31 Jan 2027"),
    # Overlap: firearms + counter-terrorism, counted in both, once in total.
    job("PC Authorised Firearms Officer (Counter Terrorism)",
        org="Ministry of Defence Police"),
    job("Dog Handler", closes="Closes 20 Dec 2026"),
    job("Crime Intelligence Analyst", ptype="staff",
        closes="Closes 5 Jan 2027"),
    # Expired: excluded everywhere.
    job("Roads Policing Officer", closes="Closes 1 Dec 2026"),
    job("Response Constable"),
]}


def skeleton():
    parts = ["<!-- t9-specialist-summary:start -->old"
             "<!-- t9-specialist-summary:end -->",
             "<!-- t9-specialist-cats:start -->old"
             "<!-- t9-specialist-cats:end -->"]
    for slug, _name, _pat in refresh.SPECS:
        parts.append(f"<!-- t9-specialist-{slug}:start -->old"
                     f"<!-- t9-specialist-{slug}:end -->")
    return "".join(parts)


class ClassifyTests(unittest.TestCase):
    def test_classification_overlap_and_expiry(self):
        grouped, unique = refresh.classify(FEED["jobs"], TODAY)
        self.assertEqual(len(grouped["firearms"]), 2)
        self.assertEqual(len(grouped["counter-terrorism"]), 1)
        self.assertEqual(len(grouped["dogs"]), 1)
        self.assertEqual(len(grouped["intelligence"]), 1)
        self.assertEqual(len(grouped["roads"]), 0)  # expired excluded
        self.assertEqual(unique, 4)  # overlap counted once

    def test_honest_zero_and_card_cap(self):
        region = refresh.spec_region("drones", "Drone-Trained Officers", [])
        self.assertIn("0 live vacancies today", region)
        self.assertIn("No live vacancies in this specialism today", region)
        many = [job(f"Intelligence Officer {i}") for i in range(11)]
        region = refresh.spec_region("intelligence", "Police Intelligence",
                                     many)
        self.assertEqual(region.count('class="dp-job"'), 8)
        self.assertIn("+ 3 more", region)
        self.assertIn("11 live vacancies", region)


class RefreshFileTests(unittest.TestCase):
    def run_refresh(self, tmp, page_text=None, feed=None):
        feed_path = tmp / "feed.json"
        feed_path.write_text(json.dumps(feed or FEED))
        page = tmp / "index.html"
        page.write_text(page_text if page_text is not None else skeleton())
        sitemap = tmp / "sitemap.xml"
        sitemap.write_text(
            "<url><loc>https://triple9careers.co.uk/specialist-police-roles/"
            "</loc><lastmod>2025-01-01</lastmod></url>")
        argv = ["--feed", str(feed_path), "--page", str(page),
                "--sitemap", str(sitemap), "--today", "2026-12-18"]
        return argv, page, sitemap

    def test_refresh_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv, page, sitemap = self.run_refresh(Path(tmp))
            self.assertEqual(refresh.main(argv), 0)
            first = page.read_text()
            self.assertIn("4 live specialist vacancies", first)
            self.assertIn('class="dp-job"', first)
            self.assertIn("0 live today", first)
            self.assertIn("<lastmod>2026-12-18</lastmod>",
                          sitemap.read_text())
            self.assertEqual(refresh.main(argv), 0)
            self.assertEqual(page.read_text(), first)

    def test_missing_marker_fails_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv, _page, _sitemap = self.run_refresh(
                Path(tmp), page_text="<p>markers gone</p>")
            with self.assertRaises(SystemExit):
                refresh.main(argv)

    def test_empty_classification_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv, _page, _sitemap = self.run_refresh(
                Path(tmp), feed={"updated": "18 Dec 2026", "jobs": []})
            with self.assertRaises(SystemExit):
                refresh.main(argv)


if __name__ == "__main__":
    unittest.main()
