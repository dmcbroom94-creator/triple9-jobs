#!/usr/bin/env python3
"""Refresh specialist department snapshots from the candidate jobs feed.

Regenerates the marked summary, category-card and per-specialism vacancy
regions on the specialist police roles page, so the static (no-JS/Google)
snapshot never drifts from the live feed. Run by publish_candidate.sh on
every daily feed publish. Same pattern as
refresh_detective_snapshot.py / refresh_leaving_snapshot.py.

Markers (must exist or the script fails loudly):
  <!-- t9-specialist-summary:start/end -->
  <!-- t9-specialist-cats:start/end -->
  <!-- t9-specialist-<slug>:start/end --> for each specialism below

Classification is by job title only (patterns carried over from the
approved 18 Dec 2026 preview). A job can appear in more than one
specialism (e.g. a counter-terrorism firearms role); the headline total
counts unique jobs. Counts are honest: a specialism with no live
vacancies shows 0 and an explicit "none today" line, never padding.
"""
import argparse
import html
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

# (slug, display name, title pattern) — order matches the page sections.
# Police, ambulance, fire and prison specialisms; title-only, honest zeros.
SPECS = [
    ("firearms", "Firearms & ARV",
     r"firearm|authorised firearms|\bAFO\b|\bARV\b|armed response|"
     r"tactical firearms"),
    ("roads", "Traffic & Roads Policing",
     r"roads policing|traffic officer|traffic polic|road policing|\bRPU\b"),
    ("dogs", "Dog Section",
     r"dog section|dog handler|police dog|dog unit|tactical dog"),
    ("npas", "NPAS & Air Support",
     r"\bNPAS\b|air support|helicopter|air observer|tactical flight"),
    ("surveillance", "Surveillance", r"surveillance"),
    ("drones", "Drone-Trained Officers",
     r"drone|\bUAV\b|unmanned|\bRPAS\b"),
    ("intelligence", "Police Intelligence", r"intelligence"),
    ("counter-terrorism", "Counter Terrorism",
     r"counter.?terror|\bCTP\b|prevent officer"),
    ("organised-crime", "Organised Crime Units",
     r"organised crime|organized crime|\bROCU\b|regional organised|"
     r"serious organised|county lines"),
    ("proactive", "Proactive & Tasking Teams",
     r"proactive|tasking team|disruption team"),
    ("hart", "Ambulance · HART", r"\bHART\b|hazardous area response"),
    ("critical-care", "Ambulance · Critical Care & Advanced Paramedic",
     r"critical care paramedic|advanced paramedic|specialist paramedic|"
     r"critical care.*paramedic|paramedic.*critical care"),
    ("air-ambulance", "Ambulance · Air Ambulance / HEMS",
     r"air ambulance|\bHEMS\b|helicopter emergency medical"),
    ("sort", "Ambulance · SORT",
     r"\bSORT\b|special operations response|specialist operations response"),
    ("usar", "Fire · USAR & Technical Rescue",
     r"\bUSAR\b|urban search and rescue|technical rescue"),
    ("hazmat", "Fire · Hazmat", r"hazmat|hazardous materials|\bCBRN\b"),
    ("rope-water", "Fire · Rope & Water Rescue",
     r"rope rescue|water rescue|swift.?water|line rescue"),
    ("aerial", "Fire · Aerial",
     r"aerial ladder|turntable ladder|aerial platform|aerial appliance"),
    ("fire-investigation", "Fire · Fire Investigation",
     r"fire investigation|fire investigator"),
    ("prison-dogs", "Prison · Search Dogs",
     r"prison.*dog|dog.*prison"),
    ("prison-tactical", "Prison · National Tactical Response",
     r"\bNTRG\b|tornado team|national tactical response"),
]
COMPILED = [(slug, name, re.compile(pat, re.I)) for slug, name, pat in SPECS]
MAX_CARDS = 8
CLOSES_RE = re.compile(r"(\d{1,2})[ -]([A-Za-z]{3,9})[ ,-]+(\d{4})")
PAGE_URL = "https://triple9careers.co.uk/specialist-police-roles/"


def parse_closes(value):
    if not isinstance(value, str):
        return None
    match = CLOSES_RE.search(value)
    if not match:
        return None
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(" ".join(match.groups()), fmt).date()
        except ValueError:
            continue
    return None


def is_live(job, today):
    closing = parse_closes(job.get("closes"))
    return closing is None or closing >= today


def sort_key(job):
    return (parse_closes(job.get("closes")) or date(9999, 1, 1),
            job.get("org", ""), job.get("title", ""))


def classify(jobs, today):
    """Return ({slug: [jobs soonest-closing first]}, unique_job_count)."""
    grouped = {slug: [] for slug, _, _ in SPECS}
    unique = set()
    for job in jobs:
        if not is_live(job, today):
            continue
        title = job.get("title", "")
        for slug, _name, pattern in COMPILED:
            if pattern.search(title):
                grouped[slug].append(job)
                unique.add(id(job))
    for slug in grouped:
        grouped[slug].sort(key=sort_key)
    return grouped, len(unique)


def card(job, name):
    esc = lambda v: html.escape(str(v or ""), quote=True)
    return (
        '<article class="dp-job"><span class="dp-tag blue">'
        + esc(name) + "</span>\n"
        + "<h3>" + esc(job.get("title")) + "</h3>\n"
        + "<p><strong>" + esc(job.get("org")) + "</strong> · "
        + esc(job.get("place")) + "</p>\n"
        + "<p>" + esc(job.get("pay")) + " · " + esc(job.get("closes")) + "</p>\n"
        + '<p><a href="' + esc(job.get("url"))
        + '" rel="noopener">View vacancy &rarr;</a></p></article>'
    )


def summary_region(feed, grouped, unique_total):
    updated = feed.get("updated") or "today"
    total = len(feed.get("jobs") or [])
    live_specs = sum(1 for jobs in grouped.values() if jobs)
    return (
        "<p>Updated <strong>" + html.escape(str(updated))
        + "</strong> from the Triple 9 feed (" + f"{total:,}"
        + " jobs) and refreshed daily. Right now there are <strong>"
        + str(unique_total) + " live specialist vacancies</strong> across "
        + str(live_specs) + " of the " + str(len(SPECS))
        + " specialisms below. A role can sit in more than one specialism "
        + "(a counter-terrorism firearms post, for example), so the "
        + "specialism counts add up to more than the headline total. "
        + "Where a specialism has nothing live, we say so — set a "
        + '<a href="/job-alerts/" style="color:#FFD21F;font-weight:700">'
        + "job alert</a> and we will tell you when "
        + "one lands.</p>"
    )


def cats_region(grouped):
    cards = []
    for slug, name, _pattern in COMPILED:
        count = len(grouped[slug])
        label = f"{count} live" if count else "0 live today"
        cards.append(
            '<a class="sp-cat" href="#' + slug + '"><strong>'
            + html.escape(name) + '</strong><span>' + label
            + "</span></a>"
        )
    return '<div class="sp-cats">' + "".join(cards) + "</div>"


def spec_region(slug, name, jobs):
    count = len(jobs)
    if not jobs:
        return (
            '<p class="sp-count">0 live vacancies today</p>\n'
            + '<p class="dp-p">No live vacancies in this specialism today — '
            + "counts refresh daily from the Triple 9 feed. "
            + '<a href="/job-alerts/">Set a job alert</a> so you never '
            + "miss one.</p>"
        )
    shown = jobs[:MAX_CARDS]
    noun = "vacancy" if count == 1 else "vacancies"
    region = (
        '<p class="sp-count">' + str(count) + " live " + noun
        + (" — soonest-closing first" if count > 1 else "") + "</p>\n"
        + '<div class="dp-grid2">'
        + "".join(card(job, name) for job in shown)
        + "</div>"
    )
    if count > MAX_CARDS:
        region += (
            '\n<p class="dp-p sp-more">+ ' + str(count - MAX_CARDS)
            + ' more in the <a href="/#feed">live feed</a>.</p>'
        )
    return region


def replace_region(page, marker, content, path):
    pattern = re.compile(
        r"(<!-- " + re.escape(marker) + r":start -->).*?(<!-- "
        + re.escape(marker) + r":end -->)",
        re.S,
    )
    new, count = pattern.subn(
        lambda m: m.group(1) + "\n" + content + "\n" + m.group(2), page, count=1)
    if count != 1:
        raise SystemExit(f"marker {marker} not found in {path}")
    return new


def bump_sitemap(sitemap, url, today):
    pattern = re.compile(
        r"(<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)[^<]*(</lastmod>)")
    sitemap, count = pattern.subn(
        r"\g<1>" + today.isoformat() + r"\g<2>", sitemap, count=1)
    if count != 1:
        raise SystemExit(f"sitemap entry not found: {url}")
    return sitemap


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", required=True)
    parser.add_argument("--page", required=True)
    parser.add_argument("--sitemap", required=True)
    parser.add_argument("--today", help="ISO date override (tests)")
    args = parser.parse_args(argv)

    feed = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    today = date.fromisoformat(args.today) if args.today else date.today()
    grouped, unique_total = classify(feed.get("jobs") or [], today)
    if not unique_total:
        raise SystemExit(
            "no specialist vacancies classified; refusing to blank the page")

    page_path = Path(args.page)
    original = page_path.read_text(encoding="utf-8")
    page = replace_region(original, "t9-specialist-summary",
                          summary_region(feed, grouped, unique_total),
                          page_path)
    page = replace_region(page, "t9-specialist-cats",
                          cats_region(grouped), page_path)
    for slug, name, _pattern in COMPILED:
        page = replace_region(page, f"t9-specialist-{slug}",
                              spec_region(slug, name, grouped[slug]),
                              page_path)
    if page != original:
        page_path.write_text(page, encoding="utf-8")
        # Only bump lastmod when the snapshot actually changed, so an
        # unchanged feed produces no commit churn.
        sitemap_path = Path(args.sitemap)
        sitemap = bump_sitemap(
            sitemap_path.read_text(encoding="utf-8"), PAGE_URL, today)
        sitemap_path.write_text(sitemap, encoding="utf-8")
    counts = ", ".join(f"{slug}={len(grouped[slug])}" for slug, _, _ in SPECS)
    print(f"specialist snapshot: {unique_total} unique ({counts})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
