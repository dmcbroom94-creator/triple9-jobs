#!/usr/bin/env python3
"""Triple 9 SEO page generator — job pages, force pages, category pages.

Runs in the daily-jobs workflow immediately after the feed is published
(and can be run by hand). Stdlib only. It never touches jobs.json, the
collectors or the runner.

What it does, from the published feed (jobs.json):
- Renders one static page per police/fire job at site/jobs/<slug>.html
  (served as /jobs/<slug>/ via .htaccess) with JobPosting + BreadcrumbList
  JSON-LD. Slug = slugified title + org + stable id (sourceJobId, else an
  id parsed from the advert URL, else a URL hash). No slug collisions are
  tolerated: a collision aborts the run before anything is written.
- datePosted is generator-first-seen, persisted in state.json (the feed
  has no firstSeenAt stamp — that pipeline change needs Dan's say-so).
  Never backdated. A job that returns after closing is treated as a new
  posting (fresh datePosted).
- baseSalary is emitted only for honest verified figures (feed pmin/pmax
  or a pay string with explicit GBP amounts): annual figures as
  unitText YEAR, explicit hourly rates as unitText HOUR. Mixed
  retainer-plus-hourly, 'See advert', rank-only and volunteer pay get no
  baseSalary. Nothing is estimated or invented (Search Console
  missing-baseSalary warning, 24 Dec 2026).
- employmentType is emitted only where the feed/title states it
  explicitly (volunteer, part/full-time, fixed-term/FTC/temporary, casual/
  zero-hours/on-call). directApply is false: applications happen on the
  employer's official advert, never on Triple 9.
- Description text is a factual summary built from feed fields (employer,
  location, pay, closing date, hours, entry route) — the honest fallback
  shape approved in staging. Advert text is never copied.
- Closed jobs (in state, no longer in the feed, or still in the feed
  with a closing date already past) flip to a "vacancy closed" page
  with no JobPosting markup and a noindex robots tag, leave
  sitemap-jobs.xml at once, and are deleted after 30 days. Expired
  jobs are also dropped from force/category page snapshots.
- site/sitemap-jobs.xml lists live job pages only (lastmod = run date).
- All 48 force pages are regenerated from the feed: baked vacancy
  snapshot, BASE fallback array, template list, intro/hero/meta from
  force_copy.json, and a "Vacancies last checked" stamp. Generated
  regions are wrapped in HTML comment markers so daily regeneration is
  idempotent; the first run converts a page, later runs replace only the
  marked regions (plus BASE, hero, meta and stamp).
- The 10 category pages (firefighter, control-room, police-staff,
  detective-transferee, prison-officer, paramedic-ambulance,
  border-force, custody, rail, sergeant/inspector transfer) regenerate
  the same way: baked cards, BASE array, count and checked stamp from
  the feed, using Python matchers that mirror each page's JS MATCH
  filter exactly. Existing intros/metas/design/URLs are preserved.
  Cards for police/fire jobs link to their /jobs/<slug>/ page (baked
  and, via an injected JOB_PAGES map, at runtime); other categories
  link to the official advert. Category pages are already in
  sitemap.xml, so no sitemap change is needed.

Everything is built and validated in memory before any file is written.
A page is only rewritten when its content actually changes (the checked
stamp therefore shows the last content change, not every daily check),
except force pages, whose stamp advances daily by design.

Usage: python3 automation/seo/generate.py [--feed PATH] [--site-dir PATH]
       [--state PATH] [--today YYYY-MM-DD] [--dry-run]
Exit code is non-zero if any page failed validation; successful pages are
still written and state only advances for completed writes.
"""
import argparse
import hashlib
import html
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SITE_URL = "https://triple9careers.co.uk"
SCOPE_CATS = ("police", "fire")
CLOSED_KEEP_DAYS = 30
LONDON = ZoneInfo("Europe/London")

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
MONTHS.update({m[:3]: n for m, n in list(MONTHS.items())})
RANK_LABELS = {"pc": "constable", "dc": "detective constable",
               "ps": "sergeant", "ds": "detective sergeant",
               "insp": "inspector", "ci": "chief inspector",
               "supt": "superintendent"}


def esc(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(s).lower())).strip("-")


def stable_id(job):
    sid = (job.get("sourceJobId") or "").strip()
    if sid:
        return re.sub(r"^posting-", "", sid)
    m = re.search(r"(\d{6,})", job.get("url", ""))
    if m:
        return m.group(1)
    return hashlib.md5(job["url"].encode()).hexdigest()[:10]


def job_slug(job):
    return slugify(job["title"]) + "-" + slugify(job["org"]) + "-" + slugify(stable_id(job))


def parse_pay(job):
    """(min, max, unitText) verified GBP figures or None.

    Never invent a figure: only feed pmin/pmax (annual) or explicit
    amounts in the pay string are used. Hourly rates are emitted as
    HOUR, not converted to a guessed annual salary. Mixed
    retainer-plus-hourly pay is left out rather than misrepresented.
    """
    pmin, pmax = job.get("pmin"), job.get("pmax")
    if pmin is not None:
        lo = int(pmin)
        hi = int(pmax) if pmax is not None else lo
        if lo >= 1000 and hi >= lo:
            return lo, hi, "YEAR"
        return None
    pay = job.get("pay", "")
    figs = [float(x.replace(",", ""))
            for x in re.findall(r"£\s*([\d,]+(?:\.\d+)?)", pay)]
    if not figs:
        return None
    if "hour" in pay.lower():
        # Explicit hourly rate(s) only; a figure >= 1000 alongside means
        # a mixed retainer/allowance package, not a plain hourly rate.
        if any(f >= 1000 for f in figs):
            return None
        lo, hi = min(figs), max(figs)
        if lo <= 0:
            return None
        num = lambda v: int(v) if float(v).is_integer() else v
        return num(lo), num(hi), "HOUR"
    lo = int(figs[0])
    hi = int(figs[1]) if len(figs) > 1 else lo
    if lo < 1000 or hi < lo:
        return None
    return lo, hi, "YEAR"


def employment_types(job):
    """Google employmentType values stated explicitly, else [].

    Only volunteer status (feed entry) and wording in the title/pay
    string are trusted; full-time is never assumed for officer/staff
    roles whose hours the feed does not state.
    """
    if job.get("entry") == "volunteer":
        return ["VOLUNTEER"]
    text = (job.get("title", "") + " " + job.get("pay", "")).lower()
    types = []
    if re.search(r"part[- ]time", text):
        types.append("PART_TIME")
    elif re.search(r"full[- ]time", text):
        types.append("FULL_TIME")
    if re.search(r"fixed[- ]term|\bftc\b|maternity cover|temporary|secondment", text):
        types.append("TEMPORARY")
    if not types and (job.get("entry") == "oncall"
                      or re.search(r"casual|zero[- ]hours|on[- ]call", text)):
        types.append("OTHER")
    return types


def parse_closes(job):
    """(date, 'HH:MM:SS') or (None, None) for open-ended adverts."""
    m = re.search(r"Closes (\d{1,2})[ -]([A-Za-z]+)[, -]+(\d{4})", job.get("closes", ""))
    if not m:
        return None, None
    month = MONTHS.get(m.group(2).lower())
    if not month:
        return None, None
    d = date(int(m.group(3)), month, int(m.group(1)))
    # TAL adverts state a 23:55 close; everything else defaults to 23:59.
    t = "23:55:00" if "tal.net" in job.get("url", "") else "23:59:00"
    return d, t


OPEN_ENDED_VALID_DAYS = 30


def valid_through_iso(job, today=None):
    """JobPosting validThrough (Google Search Console, 23 Dec 2026).

    Dated adverts: the employer's real closing date, end of that day
    Europe/London. Open-ended adverts (no closing date in the feed) must
    not invent an employer deadline, so the listing itself is given a
    rolling validity horizon: today + OPEN_ENDED_VALID_DAYS. The generator
    runs daily and flips a page to "vacancy closed" (schema removed) as
    soon as the job leaves the feed, so an open-ended posting is never
    presented as valid beyond its last daily revalidation + 30 days.
    Page copy still honestly says the advert is open-ended.
    """
    d, t = parse_closes(job)
    if not d:
        d = parse_manual_review_until(job.get("manualReviewUntil"))
        if d:
            t = "23:59:00"
    if not d:
        base = today or datetime.now(LONDON).date()
        d = base + timedelta(days=OPEN_ENDED_VALID_DAYS)
        t = "23:59:00"
    hh, mm, ss = (int(x) for x in t.split(":"))
    dt = datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=LONDON)
    return dt.isoformat()


def long_date(d):
    return d.strftime("%d %b %Y").lstrip("0")


def truncate_words(text, limit):
    if len(text) <= limit:
        return text
    if limit < 2:
        return text[:max(limit, 0)]
    cut = text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    if len(cut) < 2:  # one long word: hard cut so callers always progress
        cut = text[:limit - 1]
    return cut + "…"


def page_title(job, suffix=None):
    # Always keep the employer: truncating the title alone made different
    # forces' identical roles share one <title> (52 duplicate groups in
    # the 21 Dec 2026 SEO audit). A disambiguating suffix (place/ref) is
    # kept whole; the role, then the employer, give up space first.
    budget = 60 - len(" | Triple 9")
    title, org = job["title"], job["org"]
    tail = f", {suffix}" if suffix else ""
    both = f"{title} – {org}{tail}"
    if len(esc(both)) <= budget:
        return both + " | Triple 9"
    room = budget - len(esc(org)) - len(esc(tail)) - 3  # " – "
    if room >= 12:
        while len(esc(title)) > room:
            title = truncate_words(title, len(title) - 4)
        return f"{title} – {org}{tail} | Triple 9"
    # Long employer + suffix: shrink employer, keep suffix intact.
    org_room = budget - len(esc(tail)) - 3 - 12
    while len(esc(org)) > org_room and len(org) > 8:
        org = truncate_words(org, len(org) - 4)
    room = max(budget - len(esc(org)) - len(esc(tail)) - 3, 0)
    while title and len(esc(title)) > room:
        title = truncate_words(title, len(title) - 4)
    return f"{title} – {org}{tail} | Triple 9"

def meta_description(job):
    bits = [f"{job['title']} job at {job['org']}, {job['place']}."]
    if job.get("pay"):
        bits.append(job["pay"].rstrip(".") + ".")
    bits.append(job["closes"].rstrip(".") + ".")
    meta = re.sub(r"\s+", " ", " ".join(bits)).strip()
    while len(esc(meta)) > 160:
        meta = truncate_words(meta, len(meta) - 8)
    if len(esc(meta)) < 50:
        meta = (meta + " Apply on the official advert via Triple 9 Careers.")
        while len(esc(meta)) > 160:
            meta = truncate_words(meta, len(meta) - 8)
    return meta


def locality(place):
    p = re.sub(r",?\s*United Kingdom\s*$", "", place).strip(" ,")
    p = re.sub(r"^(Various|Multiple locations|Forcewide|Nationwide)\b\s*[–—,-]?\s*",
               "", p, flags=re.I).strip(" ,")
    first = p.split(",")[0].strip()
    return first or "United Kingdom"


def postcode(place):
    m = re.search(r"\b([A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})\b", place)
    return m.group(1) if m else None


def factual_copy(job):
    """(intro, duties, requirements) built only from feed facts."""
    org, title, place = job["org"], job["title"], job["place"]
    sentences = [f"{org} is recruiting for the role of {title}, based in {place}."]
    if job.get("cat") == "fire":
        sentences.append("This is a fire and rescue service role.")
    elif job.get("ptype") == "officer":
        sentences.append("This is a police officer role.")
    elif job.get("ptype") == "staff":
        sentences.append("This is a police staff role.")
    pay = job.get("pay", "")
    if pay:
        sentences.append(f"Pay: {pay.rstrip('.')}.")
    cdate, _ = parse_closes(job)
    if cdate:
        sentences.append(f"Applications close on {long_date(cdate)}.")
    elif "register interest" in job.get("closes", "").lower():
        sentences.append("The employer is registering interest for this role — "
                         "see the official advert for how to apply.")
    else:
        sentences.append("The advert is open-ended — check the official advert "
                         "for the closing date.")
    hours = job.get("hours")
    if hours == "shift":
        sentences.append("The role works shifts.")
    elif hours == "oncall":
        sentences.append("This is an on-call role.")
    elif hours == "flex":
        sentences.append("Flexible working may be available — see the official advert.")
    sentences.append("Full duties, shift pattern and requirements are in the "
                     "official advert — read it before applying.")
    intro = " ".join(sentences)

    duties = [f"Employer: {org}.", f"Location: {place}."]
    if pay:
        duties.append(f"Pay: {pay.rstrip('.')}.")
    duties.append(f"Closing date: {job['closes'].rstrip('.')} — adverts can "
                  "close early, so check the official advert.")
    routes = job.get("routes") or []
    if "transferee" in routes:
        duties.append("Open to serving officers looking to transfer.")
    if "rejoiner" in routes:
        duties.append("Open to former officers looking to rejoin.")
    if job.get("entry") == "volunteer":
        duties.append("This is a volunteer role.")

    requirements = ["See the official advert for the full person specification, "
                    "eligibility criteria and selection process."]
    ranks = [RANK_LABELS[r] for r in (job.get("ranks") or []) if r in RANK_LABELS]
    if ranks:
        requirements.append("Rank: " + ", ".join(ranks) + ".")
    if job.get("entry") == "new":
        requirements.append("Entry route: new entrant.")
    return intro, duties, requirements


def back_link(job, forces):
    if job.get("cat") == "police":
        for fname, copy in forces.items():
            if re.search(copy["match"], job.get("org", ""), re.I):
                return "/" + fname[:-len(".html")] + "/", copy["org"] + " jobs"
        return "/jobs-by-force-and-role/", "Jobs by force & role"
    return "/firefighter-jobs/", "Firefighter jobs"


def render_job_page(template, job, slug, first_seen, today, forces, closed_on=None, title_suffix=None):
    url = f"{SITE_URL}/jobs/{slug}/"
    back, back_label = back_link(job, forces)
    intro, duties, requirements = factual_copy(job)
    if closed_on:
        intro = (f"This vacancy — {job['title']} at {job['org']} — has closed "
                 f"and is no longer accepting applications. It was listed on "
                 f"Triple 9 until {long_date(closed_on)}. Similar live roles "
                 f"are on the jobs feed.")
        duties = [f"Employer: {job['org']}.", f"Location: {job['place']}.",
                  f"Closed: {long_date(closed_on)}."]
        requirements = ["See the live jobs feed for current vacancies with "
                        f"{job['org']} and other emergency services."]
    breadcrumb = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "Jobs", "item": SITE_URL + "/#feed"},
            {"@type": "ListItem", "position": 3, "name": job["title"], "item": url},
        ]}
    if closed_on:
        second = {"@context": "https://schema.org", "@type": "WebPage",
                  "name": page_title(job, title_suffix), "url": url,
                  "description": meta_description(job)}
    else:
        address = {"@type": "PostalAddress", "addressCountry": "GB",
                   "addressLocality": locality(job["place"])}
        pc = postcode(job["place"])
        if pc:
            address["postalCode"] = pc
        posting = {
            "@context": "https://schema.org", "@type": "JobPosting",
            "title": job["title"],
            "description": intro + " " + " ".join(duties),
            "datePosted": first_seen.isoformat(),
            "hiringOrganization": {"@type": "Organization", "name": job["org"]},
            "jobLocation": {"@type": "Place", "address": address},
            "identifier": {"@type": "PropertyValue",
                           "name": "Triple 9 reference", "value": stable_id(job)},
            "url": url,
        }
        vt = valid_through_iso(job, today)
        if vt:
            posting["validThrough"] = vt
        etypes = employment_types(job)
        if etypes:
            posting["employmentType"] = etypes[0] if len(etypes) == 1 else etypes
        # Applications are made on the employer's official advert,
        # never directly on Triple 9.
        posting["directApply"] = False
        pay_range = parse_pay(job)
        if pay_range:
            posting["baseSalary"] = {
                "@type": "MonetaryAmount", "currency": "GBP",
                "value": {"@type": "QuantitativeValue",
                          "minValue": pay_range[0], "maxValue": pay_range[1],
                          "unitText": pay_range[2]}}
        second = posting

    duties_html = ('<p style="margin: 0; font-size: 16px; line-height: 1.6; color: #3B4458">'
                   + esc(intro) + "</p>")
    duties_html += ('<ul style="margin: 0; padding-left: 20px; display: flex; '
                    'flex-direction: column; gap: 8px; font-size: 16px; '
                    'line-height: 1.55; color: #3B4458">'
                    + "".join(f"<li>{esc(d)}</li>" for d in duties) + "</ul>")
    req_html = ('<ul style="margin: 0; padding-left: 20px; display: flex; '
                'flex-direction: column; gap: 8px; font-size: 16px; '
                'line-height: 1.55; color: #3B4458">'
                + "".join(f"<li>{esc(r)}</li>" for r in requirements) + "</ul>")
    sub = f"{job['org']} · {job['place']}"
    if len(sub) > 150:
        sub = truncate_words(sub, 150)
    checked = long_date(today)
    values = {
        "{{robots}}": ("noindex, follow" if closed_on else
                       "index, follow, max-image-preview:large"),
        "{{page_title}}": esc(page_title(job, title_suffix)),
        "{{meta_description}}": esc(meta_description(job)),
        "{{canonical}}": url,
        "{{breadcrumb_jsonld}}": json.dumps(breadcrumb, ensure_ascii=False),
        "{{jobposting_jsonld}}": json.dumps(second, ensure_ascii=False),
        "{{job_title}}": esc(job["title"]),
        "{{job_sub}}": esc(sub),
        "{{checked_stamp}}": (f"This vacancy has closed · Checked on Triple 9 on {checked}"
                              if closed_on else f"Checked on Triple 9 on {checked}"),
        "{{job_org}}": esc(job["org"]),
        "{{job_place}}": esc(job["place"]),
        "{{job_pay}}": esc(job["pay"]),
        "{{job_closes}}": esc(f"Closed {long_date(closed_on)}" if closed_on else job["closes"]),
        "{{job_ref}}": esc(stable_id(job)),
        "{{job_description_html}}": duties_html,
        "{{job_requirements_html}}": req_html,
        "{{job_url}}": esc(back if closed_on else job["url"]),
        "{{apply_label}}": "See live jobs" if closed_on else "View the official advert",
        "{{back_link}}": back,
        "{{back_label}}": esc(back_label),
        "{{checked_date}}": checked,
    }
    page = template
    for token, value in values.items():
        if token not in page:
            raise ValueError(f"token missing in template: {token}")
        page = page.replace(token, value)
    if "{{" in page:
        raise ValueError(f"unreplaced token in {slug}")
    return page


def validate_job_page(page, slug, closed=False, today=None):
    errs = []
    m = re.search(r"<title>([^<]*)</title>", page)
    if not m or len(m.group(1)) > 60:
        errs.append("title missing/too long")
    m = re.search(r'<meta name="description" content="([^"]*)">', page)
    if not m or not (50 <= len(m.group(1)) <= 160):
        errs.append("meta missing/out of range")
    m = re.search(r'<link rel="canonical" href="([^"]*)">', page)
    if not m or m.group(1) != f"{SITE_URL}/jobs/{slug}/":
        errs.append("bad canonical")
    if "<h1" not in page:
        errs.append("no H1")
    robots = re.search(r'<meta name="robots" content="([^"]*)">', page)
    if closed and not (robots and "noindex" in robots.group(1)):
        errs.append("closed page not noindex")
    if not closed and robots and "noindex" in robots.group(1):
        errs.append("live page noindexed")
    if "t9-tpl" in page or "data-dc-script" in page:
        errs.append("template machinery leaked")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    if len(blocks) != 2:
        return errs + [f"expected 2 JSON-LD blocks, found {len(blocks)}"]
    try:
        crumb, second = json.loads(blocks[0]), json.loads(blocks[1])
    except json.JSONDecodeError as e:
        return errs + [f"JSON-LD parse error: {e}"]
    if crumb.get("@type") != "BreadcrumbList":
        errs.append("first block not BreadcrumbList")
    if closed:
        if second.get("@type") == "JobPosting":
            errs.append("closed page still carries JobPosting")
        return errs
    if second.get("@type") != "JobPosting":
        errs.append("second block not JobPosting")
        return errs
    for f in ("title", "description", "datePosted", "validThrough", "hiringOrganization", "jobLocation"):
        if not second.get(f):
            errs.append(f"JobPosting missing {f}")
    try:
        date.fromisoformat(second["datePosted"])
    except (KeyError, ValueError):
        errs.append("datePosted not ISO")
    if second.get("validThrough"):
        try:
            vt = datetime.fromisoformat(second["validThrough"])
            if today and vt.date() < today:
                errs.append("validThrough already past on a live page")
        except ValueError:
            errs.append("validThrough not ISO")
    if second.get("directApply") is not False:
        errs.append("directApply must be false (official advert applies)")
    sal = second.get("baseSalary", {}).get("value", {})
    if sal:
        lo, hi, unit = sal.get("minValue"), sal.get("maxValue"), sal.get("unitText")
        if not (isinstance(lo, (int, float)) and isinstance(hi, (int, float))):
            errs.append("baseSalary not numbers")
        elif unit == "YEAR" and (lo > hi or lo < 1000):
            errs.append("baseSalary nonsense")
        elif unit == "HOUR" and (lo > hi or lo <= 0 or hi >= 1000):
            errs.append("baseSalary hourly nonsense")
        if unit not in ("YEAR", "HOUR"):
            errs.append("baseSalary unitText")
        if second.get("baseSalary", {}).get("currency") != "GBP":
            errs.append("baseSalary currency")
    if len(second.get("description", "")) < 100:
        errs.append("description too short")
    if second.get("url") != f"{SITE_URL}/jobs/{slug}/":
        errs.append("JobPosting url != canonical")
    return errs


# ---------------------------------------------------------------- force pages

ARTICLE_BAKED = """<article class="t9-job" style="display: flex; flex-wrap: wrap; align-items: center; gap: 18px; padding: 18px 20px; background: #FFFFFF; border-radius: 12px; border: 2px solid #E4E7EE">
<div style="flex: 999 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 6px">
<h3 style="margin: 0; font-size: 24px; font-weight: 700; line-height: 1.1">{title}</h3>
<p style="margin: 0; color: #3B4458; font-size: 15px; display: flex; align-items: center; gap: 8px"><span>{org} · {place}</span></p>
<p style="margin: 0; font-size: 15px; font-weight: 800; color: #0B5C2E">{pay}</p>
</div>
<div class="t9-jobact" style="display: flex; align-items: center; gap: 12px 16px; flex: 1 1 auto; min-width: 0; justify-content: flex-end; flex-wrap: wrap">
<span style="font-size: 14px; font-weight: 700; color: #3B4458">{closes}</span>
<button type="button" aria-label="Share this job" style="display: inline-flex; align-items: center; gap: 6px; padding: 11px 14px; background: #FFFFFF; color: #0B1B3F; border: 2px solid #0B1B3F; border-radius: 8px; font-family: Inter, sans-serif; font-size: 14px; font-weight: 800; cursor: pointer"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7"></path><path d="M16 6l-4-4-4 4"></path><path d="M12 2v13"></path></svg>Share</button>
<a href="{url}" target="_blank" rel="noopener" style="padding: 13px 18px; background: #0B1B3F; color: #FFFFFF; border-radius: 8px; text-decoration: none; font-size: 14px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em">View job</a>
</div>
</article>"""

SECTION_H3 = ('<h3 style="margin: 4px 0 0; font-size: 24px; font-weight: 700; '
              'line-height: 1.1; color: #0B1B3F">{label}</h3>')
EMPTY_BOX = ('<div style="padding: 22px; background: #FFFFFF; border-radius: 12px; '
             'border: 2px dashed #C9D1E0; font-size: 16px; line-height: 1.55; '
             'color: #3B4458">{text}</div>')
JOBS_OPEN = '<div style="display: flex; flex-direction: column; gap: 10px">'
BTNS = '<div style="display: flex; flex-wrap: wrap; gap: 10px; justify-content: center">'


def pay_label(job):
    return job["pay"] if job["pay"].startswith("£") else "Pay: " + job["pay"]


def sort_key(job):
    d, _ = parse_closes(job)
    return (d is None, d or date(9999, 1, 1), job["title"])


def baked_sections(officers, staff, empty_text):
    parts = []
    for label, group in (("Police officer roles", officers),
                         ("Police staff &amp; specialist roles", staff)):
        if group:
            parts.append(SECTION_H3.format(label=label))
            parts += [ARTICLE_BAKED.format(
                title=esc(j["title"]), org=esc(j["org"]), place=esc(j["place"]),
                pay=esc(pay_label(j)), closes=esc(j["closes"]), url=esc(j["url"]))
                for j in group]
    if not officers and not staff:
        parts.append(EMPTY_BOX.format(text=esc(empty_text)))
    return "\n".join(parts)


def template_sections(article_tpl):
    return (
        '<sc-if value="{{hasOfficers}}">\n'
        + SECTION_H3.format(label="Police officer roles") + "\n"
        + article_tpl.replace('list="{{jobs}}"', 'list="{{officerJobs}}"', 1)
        + "\n</sc-if>\n"
        + '<sc-if value="{{hasStaff}}">\n'
        + SECTION_H3.format(label="Police staff &amp; specialist roles") + "\n"
        + article_tpl.replace('list="{{jobs}}"', 'list="{{staffJobs}}"', 1)
        + "\n</sc-if>\n"
        + '<sc-if value="{{noJobs}}">\n'
        + EMPTY_BOX.format(text="{{emptyText}}") + "\n</sc-if>")


def regenerate_force_page(src, fname, copy, jobs, today):
    """Return (new_page, matched_count). Raises ValueError on structure drift."""
    pat = re.compile(copy["match"], re.I)
    matched = [j for j in jobs
               if j.get("cat") in ("police", "control") and pat.search(j.get("org", ""))]
    matched.sort(key=sort_key)
    officers = [j for j in matched if j.get("ptype") == "officer"]
    staff = [j for j in matched if j.get("ptype") != "officer"]
    org = copy["org"]
    checked = long_date(today)
    converting = "<!--t9:vacancies-baked:start-->" not in src

    tpl_start = src.index('<template id="t9-tpl">')
    baked, template = src[:tpl_start], src[tpl_start:]

    # BASE array (both conversion and regeneration)
    m = re.search(r"const BASE = (\[.*?\]);\nconst MATCH", template, re.S)
    if not m:
        raise ValueError("BASE array not found")
    new_base = json.dumps(matched, ensure_ascii=False, separators=(",", ":"))
    template = template.replace(m.group(0), f"const BASE = {new_base};\nconst MATCH", 1)

    # renderVals split lists (conversion only; idempotent check after)
    if "officerJobs" not in template:
        old_ret = "return { jobs: list,"
        if old_ret not in template:
            raise ValueError("renderVals return not found")
        template = template.replace(
            old_ret,
            "return { jobs: list, officerJobs: list.filter((j) => j.ptype === 'officer'), "
            "staffJobs: list.filter((j) => j.ptype !== 'officer'), "
            "hasOfficers: list.some((j) => j.ptype === 'officer'), "
            "hasStaff: list.some((j) => j.ptype !== 'officer'),", 1)

    # template article model: first sc-for block, list attr normalised
    m2 = re.search(r'<sc-for list="\{\{(?:jobs|officerJobs|staffJobs)\}\}" as="job" '
                   r'hint-placeholder-count="4">.*?</sc-for>', template, re.S)
    if not m2:
        raise ValueError("template sc-for not found")
    article_tpl = re.sub(r'list="\{\{(?:jobs|officerJobs|staffJobs)\}\}"',
                         'list="{{jobs}}"', m2.group(0), count=1)
    if "{{job.title}}" not in article_tpl:
        raise ValueError("template article model unexpected")
    tpl_region = ("<!--t9:vacancies-template:start-->\n"
                  + template_sections(article_tpl)
                  + "\n<!--t9:vacancies-template:end-->")

    # empty text: preserve the page's own wording where present
    empty_m = re.search(r"No .*? jobs are listed on Triple 9 Careers\. Check back soon or visit .*? own careers pages\.",
                        baked)
    empty_text = empty_m.group(0) if empty_m else (
        f"No {org} jobs are listed on Triple 9 Careers. Check back soon or "
        f"visit {org}’s own careers pages.")
    baked_region = ("<!--t9:vacancies-baked:start-->\n"
                    + baked_sections(officers, staff, empty_text)
                    + "\n<!--t9:vacancies-baked:end-->")

    if converting:
        b0 = baked.index(JOBS_OPEN)
        b1 = baked.index(BTNS, b0)
        baked = baked[:b0] + JOBS_OPEN + "\n" + baked_region + "\n</div>\n" + baked[b1:]
        t0 = template.index(JOBS_OPEN)
        t1 = template.index(BTNS, t0)
        if '<sc-if value="{{noJobs}}">' not in template[t0:t1]:
            raise ValueError("template noJobs block not found")
        template = (template[:t0] + JOBS_OPEN + "\n" + tpl_region
                    + "\n</div>\n" + template[t1:])
    else:
        baked, n = re.subn(r"<!--t9:vacancies-baked:start-->.*?<!--t9:vacancies-baked:end-->",
                           lambda _: baked_region, baked, count=1, flags=re.S)
        if n != 1:
            raise ValueError("baked markers not replaced")
        template, n = re.subn(r"<!--t9:vacancies-template:start-->.*?<!--t9:vacancies-template:end-->",
                              lambda _: tpl_region, template, count=1, flags=re.S)
        if n != 1:
            raise ValueError("template markers not replaced")

    page = baked + template

    # intro after each '<Force> jobs' H2 (marked, re-applied every run)
    intro_html = ('<!--t9:intro:start--><p style="margin: -6px 0 0; text-align: center; '
                  'font-size: 16px; line-height: 1.6; color: #3B4458; max-width: 760px; '
                  'align-self: center">' + esc(copy["intro"]) + '</p><!--t9:intro:end-->')
    if "<!--t9:intro:start-->" in page:
        page, n = re.subn(r"<!--t9:intro:start-->.*?<!--t9:intro:end-->",
                          lambda _: intro_html, page, flags=re.S)
        if n != 2:
            raise ValueError(f"expected 2 intros, replaced {n}")
    else:
        h2_pat = re.compile(r'(<h2 class="t9-reveal" style="margin: 0; font-size: 40px; '
                            r'font-weight: 800; text-align: center">[^<]*jobs</h2>)')
        page, n = h2_pat.subn(lambda mm: mm.group(1) + "\n" + intro_html, page)
        if n != 2:
            raise ValueError(f"expected 2 jobs H2s, found {n}")

    # checked stamp after each availability notice (insert once, then update)
    stamp = ('<p style="margin: -10px 0 0; text-align: center; font-size: 13px; '
             f'color: #4A5368">Vacancies last checked {checked}.</p>')
    stamp_pat = re.compile(r'<p style="margin: -10px 0 0; text-align: center; font-size: 13px; '
                           r'color: #4A5368">Vacancies last checked [^<]*</p>')
    if stamp_pat.search(page):
        page, n = stamp_pat.subn(lambda _: stamp, page)
        if n != 2:
            raise ValueError(f"expected 2 stamps, replaced {n}")
    else:
        notice_pat = re.compile(r'(<p style="margin: -10px 0 0; text-align: center; '
                                r'font-size: 13px; color: #4A5368">'
                                r'(?:\{\{availabilityNotice\}\}|[^<]*)</p>)')
        page, n = notice_pat.subn(lambda mm: mm.group(1) + "\n" + stamp, page)
        if n != 2:
            raise ValueError(f"expected 2 availability notices, found {n}")

    # hero sub-line (baked + template copies)
    hero_pat = re.compile(r'(<p class="t9-in t9-d2" style="margin: 0; font-size: 18px; '
                          r'line-height: 1.5; color: #D5DBE8; max-width: 720px">)[^<]*(</p>)')
    page, n = hero_pat.subn(lambda mm: mm.group(1) + esc(copy["hero_sub"]) + mm.group(2), page)
    if n != 2:
        raise ValueError(f"expected 2 hero sub-lines, found {n}")

    # meta / og / twitter descriptions
    for pat_s in (r'(<meta name="description" content=")[^"]*(">)',
                  r'(<meta property="og:description" content=")[^"]*(">)',
                  r'(<meta name="twitter:description" content=")[^"]*(">)'):
        page, n = re.subn(pat_s, lambda mm: mm.group(1) + esc(copy["meta"]) + mm.group(2),
                          page, count=1)
        if n != 1:
            raise ValueError(f"meta pattern not replaced once: {pat_s}")
    if len(copy["meta"]) > 160:
        raise ValueError("meta too long")
    return page, len(matched)



# ------------------------------------------------------------- category pages

def _any_in(job, field, values):
    return any(v in values for v in (job.get(field) or []))


def parse_manual_review_until(value):
    """Manual review date in ISO ("2027-01-08") or human ("8 Jan 2027")
    form; None when absent/unparseable. Mirrors site/config.js."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2})[ -]([A-Za-z]+),?[ -](\d{4})", text)
    if not m:
        return None
    month = MONTHS.get(m.group(2).lower()) or MONTHS.get(m.group(2)[:3].lower())
    if not month:
        return None
    try:
        return date(int(m.group(3)), month, int(m.group(1)))
    except ValueError:
        return None


def _within_review(job, today):
    """Mirror the pages' withinReview JS: manually-checked listings are
    hidden once their review date has passed."""
    if "manualReviewUntil" not in job:
        return True
    parsed = parse_manual_review_until(job.get("manualReviewUntil"))
    return parsed is not None and parsed >= today


# Python mirrors of each page's JS `const MATCH = ...` filter. If a page's
# MATCH changes, change the matcher here in the same commit.
CATEGORY_MATCHERS = {
    "firefighter-jobs.html":
        lambda j, today: j.get("cat") == "fire",
    "control-room-jobs.html":
        lambda j, today: j.get("cat") == "control",
    "police-staff-jobs.html":
        lambda j, today: j.get("cat") == "police" and j.get("ptype") == "staff",
    "detective-transferee-jobs.html":
        lambda j, today: j.get("cat") == "police" and "dc" in (j.get("ranks") or []),
    "prison-officer-jobs.html":
        lambda j, today: j.get("cat") == "justice"
        and _any_in(j, "jroles", ("prison", "youth", "probation")),
    "paramedic-ambulance-jobs.html":
        lambda j, today: _within_review(j, today) and (
            j.get("cat") == "ambulance"),
    "border-force-immigration-jobs.html":
        lambda j, today: j.get("cat") == "justice"
        and _any_in(j, "jroles", ("border", "detention")),
    "custody-nurse-paramedic-jobs.html":
        lambda j, today: _within_review(j, today)
        and j.get("cat") == "ambulance"
        and _any_in(j, "skills", ("nurse", "para"))
        and (j.get("custodyHealthcare") is True
             or re.search(r"custody", j["title"] + " " + j["org"], re.I)),
    "rail-train-driver-jobs.html":
        lambda j, today: _within_review(j, today) and (
            (j.get("cat") == "civilian" and "transport" in (j.get("areas") or []))
            or re.search(r"Network Rail|National Highways|Train Driver|"
                         r"Transport for London|London Underground",
                         j["title"] + " " + j["org"], re.I)),
    "police-sergeant-inspector-transfer-jobs.html":
        lambda j, today: j.get("cat") in ("police", "control")
        and _any_in(j, "ranks", ("ps", "insp", "ci", "supt")),
}


def category_baked(matched, empty_text, slug_by_url):
    if not matched:
        return EMPTY_BOX.format(text=esc(empty_text))
    parts = []
    for j in matched:
        slug = slug_by_url.get(j["url"]) if j.get("cat") in SCOPE_CATS else None
        card = ARTICLE_BAKED.format(
            title=esc(j["title"]), org=esc(j["org"]), place=esc(j["place"]),
            pay=esc(pay_label(j)), closes=esc(j["closes"]),
            url=esc(f"/jobs/{slug}/" if slug else j["url"]))
        if slug:
            card = card.replace(' target="_blank" rel="noopener"', "", 1)
        parts.append(card)
    return "\n".join(parts)


def regenerate_category_page(src, fname, jobs, today, slug_by_url):
    """Return (new_page, matched_count). Raises ValueError on structure drift.

    Preserves the page's design, intro copy, meta, canonical and JSON-LD;
    regenerates only the vacancy regions, BASE array, JOB_PAGES map,
    baked count and checked stamp."""
    matcher = CATEGORY_MATCHERS[fname]
    matched = sorted((j for j in jobs if matcher(j, today)), key=sort_key)
    checked = long_date(today)
    converting = "<!--t9:vacancies-baked:start-->" not in src

    tpl_start = src.index('<template id="t9-tpl">')
    baked, template = src[:tpl_start], src[tpl_start:]

    # BASE array + JOB_PAGES map (runtime internal links for police/fire)
    m = re.search(r"const BASE = (\[.*?\]);\n(?:const JOB_PAGES = \{.*?\};\n)?const MATCH",
                  template, re.S)
    if not m:
        raise ValueError("BASE array not found")
    new_base = json.dumps(matched, ensure_ascii=False, separators=(",", ":"))
    job_pages = {j["url"]: f"/jobs/{slug_by_url[j['url']]}/"
                 for j in matched
                 if j.get("cat") in SCOPE_CATS and j["url"] in slug_by_url}
    template = template.replace(
        m.group(0),
        f"const BASE = {new_base};\n"
        f"const JOB_PAGES = {json.dumps(job_pages, ensure_ascii=False, separators=(',', ':'))};\n"
        "const MATCH", 1)
    # drop any JOB_PAGES from a previous run (it sat between BASE and MATCH,
    # so the regex above already swallowed it; guard against duplicates)
    if template.count("const JOB_PAGES") != 1:
        raise ValueError("JOB_PAGES duplicated")

    # runtime: prefer the internal job page where one exists
    if "JOB_PAGES[j.url]" not in template:
        if "return { ...j," in template:
            template = template.replace(
                "return { ...j,",
                "return { ...j, url: JOB_PAGES[j.url] || j.url,", 1)
        elif "({ ...j," in template:
            template = template.replace(
                "({ ...j,",
                "({ ...j, url: JOB_PAGES[j.url] || j.url,", 1)
        else:
            raise ValueError("renderVals map shape not found")

    # empty text: the page's own wording from its JS
    empty_m = re.search(r'emptyText: "([^"]*)"', template)
    empty_text = (empty_m.group(1) if empty_m else
                  "No jobs in this category are listed on Triple 9 Careers. "
                  "Check back soon.")
    baked_region = ("<!--t9:vacancies-baked:start-->\n"
                    + category_baked(matched, empty_text, slug_by_url)
                    + "\n<!--t9:vacancies-baked:end-->")

    # template region: wrap the existing sc-for + noJobs block unchanged
    tpl_m = re.search(r'<sc-for list="\{\{jobs\}\}" as="job" '
                      r'hint-placeholder-count="4">.*?</sc-for>\s*'
                      r'<sc-if value="\{\{noJobs\}\}">.*?</sc-if>',
                      template, re.S)
    if not tpl_m:
        raise ValueError("template vacancy block not found")
    if "{{job.title}}" not in tpl_m.group(0) or "{{noJobs}}" not in tpl_m.group(0):
        raise ValueError("template vacancy block unexpected")
    tpl_region = ("<!--t9:vacancies-template:start-->\n" + tpl_m.group(0)
                  + "\n<!--t9:vacancies-template:end-->")

    if converting:
        b0 = baked.index(JOBS_OPEN)
        b1 = baked.index(BTNS, b0)
        baked = baked[:b0] + JOBS_OPEN + "\n" + baked_region + "\n</div>\n" + baked[b1:]
        t0 = template.index(JOBS_OPEN)
        t1 = template.index(BTNS, t0)
        template = (template[:t0] + JOBS_OPEN + "\n" + tpl_region
                    + "\n</div>\n" + template[t1:])
    else:
        baked, n = re.subn(r"<!--t9:vacancies-baked:start-->.*?<!--t9:vacancies-baked:end-->",
                           lambda _: baked_region, baked, count=1, flags=re.S)
        if n != 1:
            raise ValueError("baked markers not replaced")
        template, n = re.subn(r"<!--t9:vacancies-template:start-->.*?<!--t9:vacancies-template:end-->",
                              lambda _: tpl_region, template, count=1, flags=re.S)
        if n != 1:
            raise ValueError("template markers not replaced")

    page = baked + template

    # baked count line ("N jobs listed" / "1 job listed" / empty)
    count_text = (f"{len(matched)} job listed" if len(matched) == 1
                  else f"{len(matched)} jobs listed" if matched else "")
    count_pat = re.compile(
        r'(<p style="margin: -10px 0 0; text-align: center; font-size: 15px; '
        r'color: #3B4458">)(?:\d+ jobs? listed)?(</p>)')
    page, n = count_pat.subn(lambda mm: mm.group(1) + count_text + mm.group(2),
                             page, count=1)
    if n != 1:
        raise ValueError("baked count line not found")

    # checked stamp after the baked availability notice (insert once,
    # then update). Baked notice is the first 13px notice paragraph;
    # the template copy carries {{availabilityNotice}} instead.
    stamp = ('<p style="margin: -10px 0 0; text-align: center; font-size: 13px; '
             f'color: #4A5368">Vacancies last checked {checked}.</p>')
    stamp_pat = re.compile(r'<p style="margin: -10px 0 0; text-align: center; font-size: 13px; '
                           r'color: #4A5368">Vacancies last checked [^<]*</p>')
    if stamp_pat.search(page):
        page, n = stamp_pat.subn(lambda _: stamp, page, count=1)
        if n != 1:
            raise ValueError("stamp not replaced")
    else:
        notice_pat = re.compile(r'(<p style="margin: -10px 0 0; text-align: center; '
                                r'font-size: 13px; color: #4A5368">[^<{][^<]*</p>)')
        page, n = notice_pat.subn(lambda mm: mm.group(1) + "\n" + stamp,
                                  page, count=1)
        if n != 1:
            raise ValueError("baked availability notice not found")
    return page, len(matched)

def _normalise_stamps(page):
    page = re.sub(r"Checked on Triple 9 on [^<·]+", "Checked on Triple 9 on DATE", page)
    page = re.sub(r"last checked on [^<—]+", "last checked on DATE", page)
    return page


def _changed(path, content):
    """True if the file needs writing. Stamp-only differences don't count,
    so live job pages don't churn every day just for the checked date."""
    if not path.exists():
        return True
    return _normalise_stamps(path.read_text(encoding="utf-8")) != _normalise_stamps(content)


# --------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", default=str(ROOT / "jobs.json"))
    ap.add_argument("--site-dir", default=str(ROOT / "site"))
    ap.add_argument("--state", default=str(HERE / "state.json"))
    ap.add_argument("--today", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    today = (date.fromisoformat(args.today) if args.today
             else datetime.now(LONDON).date())
    feed = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    # A job whose closing date has passed is expired even if a collector
    # left it in the feed: it must not keep a live JobPosting, a sitemap
    # entry, or a card on force/category snapshots (21 Dec 2026 audit:
    # 64 past-validThrough postings, dead Justice URLs on static pages).
    def _expired(job):
        closes, _ = parse_closes(job)
        return closes is not None and closes < today
    jobs = [j for j in feed["jobs"] if not _expired(j)]
    expired_in_feed = len(feed["jobs"]) - len(jobs)
    if expired_in_feed:
        print(f"dropped {expired_in_feed} expired jobs still in feed")
    in_scope = [j for j in jobs if j.get("cat") in SCOPE_CATS]
    print(f"feed: {len(jobs)} jobs ({len(in_scope)} police/fire), "
          f"updated {feed.get('updated')}; today {today.isoformat()}")

    template = (HERE / "job-page-template.html").read_text(encoding="utf-8")
    forces = json.loads((HERE / "force_copy.json").read_text(encoding="utf-8"))
    state_path = Path(args.state)
    state = (json.loads(state_path.read_text(encoding="utf-8"))
             if state_path.exists() else {})
    site_dir = Path(args.site_dir)
    jobs_dir = site_dir / "jobs"

    # --- plan job pages ---------------------------------------------------
    by_slug = {}
    for job in in_scope:
        slug = job_slug(job)
        if slug in by_slug:
            print(f"ERROR: slug collision {slug}", file=sys.stderr)
            return 1
        by_slug[slug] = job

    # Title disambiguation: same role + same employer reposted (or live
    # alongside its closed predecessor) still duplicates. Add place,
    # then the advert reference, only where titles actually collide.
    from collections import Counter
    _all = [(slug, job) for slug, job in by_slug.items()]
    _all += [(slug, prev["job"]) for slug, prev in state.items()
             if slug not in by_slug]
    _counts = Counter(page_title(job) for _, job in _all)
    title_suffix = {}
    for slug, job in _all:
        if _counts[page_title(job)] > 1:
            title_suffix[slug] = truncate_words(locality(job["place"]), 24)
    _counts2 = Counter(page_title(job, title_suffix.get(slug))
                       for slug, job in _all)
    for slug, job in _all:
        if _counts2[page_title(job, title_suffix.get(slug))] > 1:
            title_suffix[slug] = f"ref {stable_id(job)[-8:]}"
    _counts3 = Counter(page_title(job, title_suffix.get(slug))
                       for slug, job in _all)
    for slug, job in _all:
        # Same advert, title changed: closed predecessor vs live page.
        if (_counts3[page_title(job, title_suffix.get(slug))] > 1
                and state.get(slug, {}).get("closed")):
            title_suffix[slug] = (f"closed {state[slug]['closed']} " f"ref {stable_id(job)[-6:]}")

    errors = []
    writes = {}    # path -> content
    deletes = []   # paths
    new_state = {}

    for slug, job in sorted(by_slug.items()):
        prev = state.get(slug)
        if prev and not prev.get("closed"):
            first_seen = date.fromisoformat(prev["first_seen"])
        else:
            first_seen = today  # new, or returned after closing: fresh posting
        try:
            page = render_job_page(template, job, slug, first_seen, today, forces,
                                   title_suffix=title_suffix.get(slug))
        except ValueError as e:
            errors.append(f"{slug}: {e}")
            if prev:
                new_state[slug] = prev
            continue
        errs = validate_job_page(page, slug, today=today)
        if errs:
            errors.append(f"{slug}: " + "; ".join(errs))
            if prev:
                new_state[slug] = prev
            continue
        new_state[slug] = {"first_seen": first_seen.isoformat(), "closed": None,
                           "job": {k: job.get(k) for k in
                                   ("title", "org", "place", "pay", "closes", "url",
                                    "cat", "ptype", "hours", "entry", "ranks",
                                    "routes", "sourceJobId")}}
        path = jobs_dir / f"{slug}.html"
        if _changed(path, page):
            writes[path] = page

    closed_kept = 0
    for slug, prev in sorted(state.items()):
        if slug in by_slug:
            continue
        closed_on = (date.fromisoformat(prev["closed"]) if prev.get("closed")
                     else today)
        if (today - closed_on).days > CLOSED_KEEP_DAYS:
            path = jobs_dir / f"{slug}.html"
            if path.exists():
                deletes.append(path)
            continue
        job = prev["job"]
        first_seen = date.fromisoformat(prev["first_seen"])
        try:
            page = render_job_page(template, job, slug, first_seen, today,
                                   forces, closed_on=closed_on,
                                   title_suffix=title_suffix.get(slug))
        except ValueError as e:
            errors.append(f"{slug} (closed): {e}")
            new_state[slug] = prev
            continue
        errs = validate_job_page(page, slug, closed=True, today=today)
        if errs:
            errors.append(f"{slug} (closed): " + "; ".join(errs))
            new_state[slug] = prev
            continue
        new_state[slug] = {"first_seen": prev["first_seen"],
                           "closed": closed_on.isoformat(), "job": job}
        closed_kept += 1
        path = jobs_dir / f"{slug}.html"
        if _changed(path, page):
            writes[path] = page

    # --- sitemap-jobs.xml ---------------------------------------------------
    urls = sorted(by_slug)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for slug in urls:
        sm.append(f"  <url><loc>{SITE_URL}/jobs/{slug}/</loc>"
                  f"<lastmod>{today.isoformat()}</lastmod>"
                  f"<changefreq>daily</changefreq><priority>0.7</priority></url>")
    sm.append("</urlset>")
    sitemap = "\n".join(sm) + "\n"
    sm_path = site_dir / "sitemap-jobs.xml"
    if not sm_path.exists() or sm_path.read_text(encoding="utf-8") != sitemap:
        writes[sm_path] = sitemap

    # --- force pages --------------------------------------------------------
    force_counts = {}
    for fname, copy in sorted(forces.items()):
        path = site_dir / fname
        if not path.exists():
            errors.append(f"{fname}: force page missing")
            continue
        src = path.read_text(encoding="utf-8")
        try:
            page, count = regenerate_force_page(src, fname, copy, jobs, today)
        except (ValueError, IndexError) as e:
            errors.append(f"{fname}: {e}")
            continue
        force_counts[fname] = count
        if page != src:
            writes[path] = page

    # --- category pages -----------------------------------------------------
    slug_by_url = {job["url"]: slug for slug, job in by_slug.items()}
    category_counts = {}
    for fname in sorted(CATEGORY_MATCHERS):
        path = site_dir / fname
        if not path.exists():
            errors.append(f"{fname}: category page missing")
            continue
        src = path.read_text(encoding="utf-8")
        try:
            page, count = regenerate_category_page(src, fname, jobs, today,
                                                   slug_by_url)
        except (ValueError, IndexError) as e:
            errors.append(f"{fname}: {e}")
            continue
        category_counts[fname] = count
        if page != src:
            writes[path] = page


    # --- homepage feed date/count stamp ---------------------------------
    # The homepage static fallback (badge, saved-jobs notice, UPDATED /
    # FALLBACK_COUNT consts, see-all count) must never lag the feed
    # (Dan, 15 Dec 2026: "Still says 14th"). Stamp it from the just-
    # published feed on every daily run; the workflow commits
    # site/index.html alongside the generated pages.
    hp_path = site_dir / "index.html"
    updated = (feed.get("updated") or "").strip()
    if hp_path.exists() and re.fullmatch(r"\d{1,2} [A-Z][a-z]{2} \d{4}", updated):
        hp = hp_path.read_text(encoding="utf-8")
        n = len(jobs)
        hp2 = re.sub(r"(Jobs feed updated )\d{1,2} [A-Z][a-z]{2} \d{4}"
                     r"(?: &middot; \d+ jobs| \u00b7 \d+ jobs)?",
                     rf"\g<1>{updated} &middot; {n} jobs", hp)
        hp2 = re.sub(r'(id="t9-feed-notice-date">)\d{1,2} [A-Z][a-z]{2} \d{4}(</span>)',
                     rf"\g<1>{updated}\g<2>", hp2)
        hp2 = re.sub(r"(Showing saved jobs from )\d{1,2} [A-Z][a-z]{2} \d{4}",
                     rf"\g<1>{updated}", hp2)
        hp2 = re.sub(r"(const UPDATED = ')\d{1,2} [A-Z][a-z]{2} \d{4}(')",
                     rf"\g<1>{updated}\g<2>", hp2)
        hp2 = re.sub(r"(const FALLBACK_COUNT = )\d+",
                     rf"\g<1>{n}", hp2)
        hp2 = re.sub(r'(id="t9-feed-count">)\d+(</span>)',
                     rf"\g<1>{n}\g<2>", hp2)
        hp2 = re.sub(r"(see all )\d+( jobs)", rf"\g<1>{n}\g<2>", hp2)
        if hp2 != hp:
            writes[hp_path] = hp2
            print(f"homepage stamped: {updated}, {n} jobs")

    print(f"job pages: {len(by_slug)} live, {closed_kept} closed-kept, "
          f"{len(deletes)} to delete; force pages: {len(force_counts)} "
          f"({sum(force_counts.values())} vacancies); "
          f"category pages: {len(category_counts)} "
          f"({sum(category_counts.values())} vacancies); "
          f"{len(writes)} files to write")
    for fname, count in sorted(category_counts.items()):
        print(f"  category {fname}: {count}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    if args.dry_run:
        print("dry run: nothing written")
        return 1 if errors else 0

    jobs_dir.mkdir(parents=True, exist_ok=True)
    for path, content in sorted(writes.items()):
        path.write_text(content, encoding="utf-8")
    for path in deletes:
        path.unlink()
    state_json = json.dumps(new_state, indent=1, sort_keys=True,
                            ensure_ascii=False) + "\n"
    if not state_path.exists() or state_path.read_text(encoding="utf-8") != state_json:
        state_path.write_text(state_json, encoding="utf-8")
        print(f"state updated: {len(new_state)} tracked pages")
    print(f"wrote {len(writes)} files, deleted {len(deletes)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
