import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import refresh_leaving_snapshot as snap

PAGE = (
    '<p class="updated" id="feed-updated">Snapshot from the Triple 9 live '
    'jobs feed, updated 13 Dec 2026. This list refreshes from the feed when '
    'the page loads.</p>'
    '<p>That means the list is sometimes short. We would rather show you '
    'three genuine options than pad the page with consultant posts.</p>'
    '<div id="job-list"><article class="job">old</article></div>\n'
    '<p><a class="btn" href="/jobs-for-ex-police/">All</a></p>')


def job(**kw):
    base = {"title": "Fraud Manager", "org": "Veritau", "cat": "civilian",
            "pay": "£45,529 – £49,817", "pmax": 49817, "place": "York",
            "hours": "flex", "closes": "Closes 22 Dec 2026",
            "url": "https://example.invalid/job", "areas": ["investigation"]}
    base.update(kw)
    return base


class LeavingSnapshotTests(unittest.TestCase):
    def test_filter_and_refresh(self):
        feed = {"updated": "17 Dec 2026", "jobs": [
            job(),
            job(title="Consultant Nurse", org="NHS"),          # clinical
            job(org="Yorkshire Police"),                       # police org
            job(pay="£30,000", pmax=30000),                    # under £40k
            job(cat="police"),                                 # wrong cat
        ]}
        page, n = snap.refresh_page(PAGE, feed)
        self.assertEqual(n, 1)
        self.assertIn("updated 17 Dec 2026. 1 qualifying", page)
        self.assertIn("leaves 1 genuine options", page)
        self.assertIn("Corporate", page.replace("Fraud Manager", "Corporate"))
        self.assertNotIn("old</article>", page)

    def test_idempotent(self):
        feed = {"updated": "17 Dec 2026", "jobs": [job()]}
        once, _ = snap.refresh_page(PAGE, feed)
        twice, _ = snap.refresh_page(once, feed)
        self.assertEqual(once, twice)

    def test_missing_marker_fails(self):
        with self.assertRaises(ValueError):
            snap.refresh_page("<p>no markers</p>",
                              {"updated": "17 Dec 2026", "jobs": []})

    def test_sitemap_lastmod(self):
        sm = ("<url><loc>https://triple9careers.co.uk/"
              "leaving-police-civilian-jobs/</loc>"
              "<lastmod>2026-12-16</lastmod></url>")
        out = snap.refresh_sitemap(sm, {"updated": "17 Dec 2026"})
        self.assertIn("<lastmod>2026-12-17</lastmod>", out)


if __name__ == "__main__":
    unittest.main()
