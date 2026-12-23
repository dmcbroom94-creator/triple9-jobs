"""Tests for automation/seo/generate.py category-page regeneration."""
import importlib.util
import json
import re
import unittest
from datetime import date
from pathlib import Path

SEO = Path(__file__).resolve().parent.parent / "seo"
spec = importlib.util.spec_from_file_location("seo_generate", SEO / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

TODAY = date(2026, 12, 11)


def job(**kw):
    base = {"cat": "police", "title": "Role", "org": "Force", "place": "Town",
            "pay": "£30,000", "closes": "Closes 31 Dec 2026",
            "url": "https://example.com/job/123456"}
    base.update(kw)
    return base


class CategoryMatcherTests(unittest.TestCase):
    def match(self, fname, j):
        return bool(gen.CATEGORY_MATCHERS[fname](j, TODAY))

    def test_all_ten_pages_covered(self):
        self.assertEqual(len(gen.CATEGORY_MATCHERS), 10)

    def test_firefighter_and_control(self):
        self.assertTrue(self.match("firefighter-jobs.html", job(cat="fire")))
        self.assertFalse(self.match("firefighter-jobs.html", job(cat="police")))
        self.assertTrue(self.match("control-room-jobs.html", job(cat="control")))

    def test_staff_and_ranks(self):
        self.assertTrue(self.match("police-staff-jobs.html", job(ptype="staff")))
        self.assertFalse(self.match("police-staff-jobs.html", job(ptype="officer")))
        self.assertTrue(self.match("detective-transferee-jobs.html",
                                   job(ranks=["dc"])))
        self.assertFalse(self.match("detective-transferee-jobs.html",
                                    job(ranks=["ds"])))
        self.assertTrue(self.match(
            "police-sergeant-inspector-transfer-jobs.html",
            job(cat="control", ranks=["ps"])))
        self.assertFalse(self.match(
            "police-sergeant-inspector-transfer-jobs.html", job(ranks=["pc"])))

    def test_justice_roles(self):
        self.assertTrue(self.match("prison-officer-jobs.html",
                                   job(cat="justice", jroles=["probation"])))
        self.assertFalse(self.match("prison-officer-jobs.html",
                                    job(cat="justice", jroles=["border"])))
        self.assertTrue(self.match("border-force-immigration-jobs.html",
                                   job(cat="justice", jroles=["detention"])))

    def test_paramedic_and_review_window(self):
        self.assertTrue(self.match("paramedic-ambulance-jobs.html",
                                   job(cat="ambulance")))
        self.assertFalse(self.match("paramedic-ambulance-jobs.html",
                                    job(cat="civilian", areas=["medical"])))
        self.assertFalse(self.match(
            "paramedic-ambulance-jobs.html",
            job(cat="ambulance", manualReviewUntil="2026-11-28")))
        self.assertTrue(self.match(
            "paramedic-ambulance-jobs.html",
            job(cat="ambulance", manualReviewUntil="2027-01-31")))

    def test_custody_and_rail(self):
        self.assertTrue(self.match(
            "custody-nurse-paramedic-jobs.html",
            job(cat="ambulance", skills=["nurse"], title="Custody Nurse")))
        self.assertFalse(self.match(
            "custody-nurse-paramedic-jobs.html",
            job(cat="ambulance", skills=["nurse"], title="Ward Nurse")))
        self.assertTrue(self.match("rail-train-driver-jobs.html",
                                   job(cat="civilian", areas=["transport"])))
        self.assertTrue(self.match("rail-train-driver-jobs.html",
                                   job(cat="civilian", org="Network Rail")))
        self.assertFalse(self.match("rail-train-driver-jobs.html",
                                    job(cat="civilian", areas=["medical"])))


PAGE = """<!DOCTYPE html><html><head><title>Firefighter jobs | Triple 9</title>
<meta name="description" content="Fire jobs across Britain, wholetime and on-call roles listed daily.">
<link rel="canonical" href="https://triple9careers.co.uk/firefighter-jobs/">
</head><body>
<section><h2 class="t9-reveal" style="margin: 0; font-size: 40px; font-weight: 800; text-align: center">Job listings</h2>
<p style="margin: -10px 0 0; text-align: center; font-size: 15px; color: #3B4458">1 job listed</p>
<p style="margin: -10px 0 0; text-align: center; font-size: 13px; color: #4A5368">Showing saved listings, which may be out of date.</p>
<div style="display: flex; flex-direction: column; gap: 10px">
<article class="t9-job">stale</article>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 10px; justify-content: center"><a href="./">See all jobs</a></div>
</section>
<template id="t9-tpl">
<section><h2>Job listings</h2>
<p style="margin: -10px 0 0; text-align: center; font-size: 15px; color: #3B4458">{{countText}}</p>
<p style="margin: -10px 0 0; text-align: center; font-size: 13px; color: #4A5368">{{availabilityNotice}}</p>
<div style="display: flex; flex-direction: column; gap: 10px">
<sc-for list="{{jobs}}" as="job" hint-placeholder-count="4">
<article class="t9-job"><h3>{{job.title}}</h3><a href="{{job.url}}">View job</a></article>
</sc-for>
<sc-if value="{{noJobs}}">
<div>{{emptyText}}</div>
</sc-if>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 10px; justify-content: center"><a href="./">See all jobs</a></div>
</section>
<script type="text/x-dc" data-dc-script>
const BASE = [{"cat": "fire", "title": "Stale", "org": "Old", "place": "X", "pay": "£1", "closes": "Closes 1 Nov 2026", "url": "https://example.com/old"}];
const MATCH = (j) => j.cat === 'fire';
class Component extends DCLogic {
  renderVals() {
    const list = (this.state.remote || BASE).map((j) => { return { ...j, payLabel: j.pay }; });
    return { jobs: list, noJobs: list.length === 0, emptyText: "No fire jobs listed. Check back soon." };
  }
}
</script>
</template>
</body></html>"""


class CategoryRegenerationTests(unittest.TestCase):
    def setUp(self):
        self.jobs = [
            job(cat="fire", title="Firefighter", org="Avon Fire",
                url="https://example.com/fire/111111"),
            job(cat="fire", title="On-call Firefighter", org="Kent Fire",
                closes="Closes 20 Dec 2026",
                url="https://example.com/fire/222222"),
            job(cat="police", title="Constable",
                url="https://example.com/police/333333"),
        ]
        self.slugs = {self.jobs[0]["url"]: "firefighter-avon-fire-111111",
                      self.jobs[1]["url"]: "on-call-firefighter-kent-fire-222222"}

    def regen(self, src):
        return gen.regenerate_category_page(
            src, "firefighter-jobs.html", self.jobs, TODAY, self.slugs)

    def test_conversion(self):
        page, count = self.regen(PAGE)
        self.assertEqual(count, 2)
        baked = page[:page.index('<template id="t9-tpl">')]
        self.assertEqual(baked.count('class="t9-job"'), 2)
        self.assertNotIn("stale", baked)
        self.assertIn("2 jobs listed", baked)
        self.assertIn("Vacancies last checked 11 Dec 2026.", baked)
        # internal job-page links, no target=_blank
        self.assertIn('href="/jobs/firefighter-avon-fire-111111/"', baked)
        self.assertNotIn('href="/jobs/firefighter-avon-fire-111111/" target', baked)
        # BASE refreshed, JOB_PAGES injected once, runtime override present
        m = re.search(r"const BASE = (\[.*?\]);\nconst JOB_PAGES", page, re.S)
        self.assertEqual(len(json.loads(m.group(1))), 2)
        self.assertEqual(page.count("const JOB_PAGES"), 1)
        self.assertIn("url: JOB_PAGES[j.url] || j.url", page)
        # meta/canonical preserved
        self.assertIn("Fire jobs across Britain", page)
        self.assertIn('rel="canonical"', page)

    def test_idempotent(self):
        page, _ = self.regen(PAGE)
        again, count = self.regen(page)
        self.assertEqual(count, 2)
        self.assertEqual(again, page)

    def test_empty_category(self):
        page, count = gen.regenerate_category_page(
            PAGE, "firefighter-jobs.html", [self.jobs[2]], TODAY, {})
        self.assertEqual(count, 0)
        baked = page[:page.index('<template id="t9-tpl">')]
        self.assertIn("No fire jobs listed. Check back soon.", baked)
        self.assertNotIn('class="t9-job"', baked)


class JobPageExpiryTests(unittest.TestCase):
    """21 Dec 2026 audit: closed pages were indexable, titles duplicated
    across forces, expired postings kept past validThrough."""

    def render(self, j, closed_on=None):
        template = (SEO / "job-page-template.html").read_text(encoding="utf-8")
        slug = gen.job_slug(j)
        page = gen.render_job_page(template, j, slug, TODAY, TODAY, {},
                                   closed_on=closed_on)
        return slug, page

    def test_closed_page_is_noindex_without_jobposting(self):
        slug, page = self.render(job(), closed_on=TODAY)
        self.assertIn('<meta name="robots" content="noindex, follow">', page)
        self.assertNotIn('"@type": "JobPosting"', page)
        self.assertEqual(gen.validate_job_page(page, slug, closed=True,
                                               today=TODAY), [])

    def test_live_page_is_indexable(self):
        slug, page = self.render(job())
        self.assertIn('content="index, follow', page)
        self.assertEqual(gen.validate_job_page(page, slug, today=TODAY), [])

    def test_title_keeps_employer_so_forces_differ(self):
        a = gen.page_title(job(
            title="Transferee and Re-Joiner Police Constables",
            org="Kent Police"))
        b = gen.page_title(job(
            title="Transferee and Re-Joiner Police Constables",
            org="Essex Police"))
        self.assertNotEqual(a, b)
        self.assertIn("Kent Police", a)
        self.assertLessEqual(len(a), 60)
        self.assertLessEqual(len(b), 60)

    def test_open_ended_job_gets_rolling_valid_through(self):
        # Search Console 23 Dec 2026: missing validThrough on open-ended
        # adverts. No employer deadline is invented; the listing gets a
        # rolling today+30d validity horizon, refreshed by the daily run.
        j = job(closes="Open – see advert")
        slug, page = self.render(j)
        self.assertIn('"validThrough": "2027-01-10T23:59:00+00:00"', page)
        self.assertEqual(gen.validate_job_page(page, slug, today=TODAY), [])

    def test_dated_job_valid_through_is_closing_date(self):
        j = job(closes="Closes 4 Jan 2027")
        slug, page = self.render(j)
        self.assertIn('"validThrough": "2027-01-04T23:59:00+00:00"', page)

    def test_past_valid_through_fails_validation(self):
        j = job(closes="Closes 1 Dec 2026")
        slug, page = self.render(j)
        errs = gen.validate_job_page(page, slug, today=TODAY)
        self.assertTrue(any("validThrough" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
