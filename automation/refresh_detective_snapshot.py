#!/usr/bin/env python3
"""Refresh detective vacancy snapshots from the candidate jobs feed.

Regenerates the marked vacancy regions on the detective pathways page and
the joining page, plus the detective rank-coverage counts, so the static
(no-JS/Google) snapshot never drifts from the live feed. Run by
publish_candidate.sh on every daily feed publish (Dan, 17 Dec 2026).

Markers (must exist or the script fails loudly):
  detective page: <!-- t9-detective-vacancies:start/end -->
                  <!-- t9-detective-ranks:start/end -->
  joining page:   <!-- t9-joining-detective-vacancies:start/end -->
"""
import argparse
import html
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

DIRECT_RE = re.compile(
    r"dcep|dcdhep|detective (constable )?(entry|pathway)|"
    r"entry programme.*detective|pcep detective|detective pathway|"
    r"trainee detective|direct entry detective|"
    r"student officer.*detective|detective constable.*new recruits|"
    r"new recruits.*detective",
    re.I,
)
TRANS_RE = re.compile(r"transferee|re-?joiner|transferring", re.I)
STAFF_RE = re.compile(
    r"staff (support )?investigator|support investigator|"
    r"investigator \(adecco",
    re.I,
)
CLOSES_RE = re.compile(r"(\d{1,2})[ -]([A-Za-z]{3,9})[ ,-]+(\d{4})")

RANKS = [
    ("Detective Constable (DC)", re.compile(r"detective constable|\bDC\b", re.I)),
    ("Detective Sergeant (DS)", re.compile(r"detective sergeant|\bDS\b", re.I)),
    ("Detective Inspector (DI)", re.compile(r"detective inspector|\bDI\b", re.I)),
    ("Detective Chief Inspector (DCI)",
     re.compile(r"detective chief inspector|\bDCI\b", re.I)),
    ("Detective Superintendent",
     re.compile(r"(?<!chief )detective superintendent", re.I)),
    ("Detective Chief Superintendent",
     re.compile(r"detective chief superintendent", re.I)),
]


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
    direct, staff, trans = [], [], []
    for job in jobs:
        if not is_live(job, today):
            continue
        title = job.get("title", "")
        if (job.get("cat") == "police" and job.get("ptype") == "officer"
                and DIRECT_RE.search(title) and not TRANS_RE.search(title)):
            direct.append(job)
        elif job.get("ptype") == "staff" and STAFF_RE.search(title):
            staff.append(job)
        elif (job.get("ptype") == "officer"
              and (TRANS_RE.search(title)
                   or set(job.get("routes") or []) & {"transferee", "rejoiner"})
              and ("detective constable" in title.lower()
                   or "dc" in (job.get("ranks") or []))):
            trans.append(job)
    direct.sort(key=sort_key)
    staff.sort(key=sort_key)
    trans.sort(key=sort_key)
    # Dedupe transferee list by org + normalised title (feed overlaps).
    seen, deduped = set(), []
    for job in trans:
        key = (job.get("org", "").lower(),
               re.sub(r"[^a-z0-9]+", " ", job.get("title", "").lower()).strip())
        if key not in seen:
            seen.add(key)
            deduped.append(job)
    return direct, staff, deduped


def route_label(job, kind):
    title = job.get("title", "")
    low = title.lower()
    if kind == "direct":
        if "dcdhep" in low or "degree holder" in low:
            return "Direct entry · Detective DHEP"
        if "dcep" in low and "pcep" in low:
            return "Direct entry · PCEP/DCEP"
        if "dcep" in low:
            return "Direct entry · DCEP"
        if "pcep detective" in low:
            return "Direct entry · PCEP Detective"
        if "detective pathway" in low:
            return "Direct entry · PCEP detective pathway"
        if "trainee detective" in low:
            return "Direct entry · Trainee DC"
        if "direct entry" in low:
            return "Direct entry · Degree"
        return "Direct entry"
    if kind == "staff":
        if "pip" in low and ("level 2" in low or "pip2" in low):
            label = "Staff investigator · PIP2"
            return label + " FTC" if "ftc" in low else label
        if "level 2" in low:
            return "Staff investigator · Level 2"
        return "Staff investigator · PIP not stated"
    has_trans = "transferee" in low or "transferring" in low
    has_rejoin = "rejoiner" in low or "re-joiner" in low
    if has_trans and has_rejoin:
        return "Transferee / rejoiner DC"
    if has_rejoin:
        return "Rejoiner DC"
    return "Transferee DC"


def card(job, kind):
    esc = lambda v: html.escape(str(v or ""), quote=True)
    return (
        '<article class="dp-job"><span class="dp-tag blue">'
        + esc(route_label(job, kind)) + "</span>\n"
        + "<h3>" + esc(job.get("title")) + "</h3>\n"
        + "<p><strong>" + esc(job.get("org")) + "</strong> · "
        + esc(job.get("place")) + "</p>\n"
        + "<p>" + esc(job.get("pay")) + " · " + esc(job.get("closes")) + "</p>\n"
        + '<p><a href="' + esc(job.get("url"))
        + '" rel="noopener">View vacancy &rarr;</a></p></article>'
    )


def grid(jobs, kind):
    return '<div class="dp-grid2">' + "".join(card(j, kind) for j in jobs) + "</div>"


def detective_region(feed, direct, staff, trans):
    updated = feed.get("updated") or "today"
    total = len(feed.get("jobs") or [])
    shown_trans = trans[:8]
    intro = (
        '<p class="dp-p">Updated <strong>' + html.escape(str(updated))
        + "</strong> from the Triple 9 feed (" + f"{total:,}"
        + " jobs) and refreshed daily. Below: current direct-entry/trainee "
        + "detective routes (" + str(len(direct))
        + "), police staff investigator openings (" + str(len(staff))
        + "), and the soonest-closing DC transferee/rejoiner routes ("
        + str(len(shown_trans)) + " of " + str(len(trans))
        + ') — the full transferee list is on the <a href="/detective-transferee-jobs/">'
        + "detective jobs page</a>. Police Now's National Detective Programme was "
        + "<strong>closed</strong> at our 17 Dec 2026 check (register interest for "
        + "the next intake). Direct-entry intakes open and close fast, and some "
        + "transferee adverts are open-ended — if a link has closed, search the "
        + "live feed for the next intake and set an alert.</p>\n"
    )
    return intro + (
        '<div class="dp-grid2">'
        + "".join(card(j, "direct") for j in direct)
        + "".join(card(j, "staff") for j in staff)
        + "".join(card(j, "trans") for j in shown_trans)
        + "</div>"
    )


def joining_region(feed, direct):
    updated = feed.get("updated") or "today"
    total = len(feed.get("jobs") or [])
    shown = direct[:6]
    intro = (
        '<p class="dp-p">Updated <strong>' + html.escape(str(updated))
        + "</strong> from the Triple 9 feed (" + f"{total:,}"
        + " jobs) and refreshed daily. Below: the soonest-closing direct-entry "
        + "detective routes (" + str(len(shown)) + " of " + str(len(direct))
        + ') — the full list, staff investigator openings and transferee/rejoiner '
        + 'routes are in our <a href="/how-to-become-a-detective/">detective '
        + "pathways guide</a>. Police Now's National Detective Programme was "
        + "<strong>closed</strong> at our 17 Dec 2026 check. Direct-entry intakes "
        + "open and close fast — if a link has closed, search the live feed for "
        + "the next intake and set an alert.</p>\n"
    )
    return intro + grid(shown, "direct")


def ranks_region(feed, today):
    jobs = [j for j in (feed.get("jobs") or []) if is_live(j, today)]
    rows = []
    for label, pattern in RANKS:
        count = sum(1 for j in jobs if pattern.search(j.get("title", "")))
        note = ("currently advertised on Triple 9" if count
                else "none currently advertised on Triple 9")
        rows.append(
            '<tr><td data-label="Rank">' + label + '</td>'
            + '<td data-label="Live adverts">' + str(count) + "</td>"
            + '<td data-label="Coverage">' + note + "</td></tr>"
        )
    return (
        '<div class="dp-tablewrap"><table class="dp-table"><thead><tr>'
        "<th>Rank</th><th>Live adverts</th><th>Coverage</th></tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table></div>"
    )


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


def bump_sitemap(sitemap, urls, today):
    stamp = today.isoformat()
    for url in urls:
        pattern = re.compile(
            r"(<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)[^<]*(</lastmod>)")
        sitemap, count = pattern.subn(r"\g<1>" + stamp + r"\g<2>", sitemap, count=1)
        if count != 1:
            raise SystemExit(f"sitemap entry not found: {url}")
    return sitemap


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", required=True)
    parser.add_argument("--detective", required=True)
    parser.add_argument("--joining", required=True)
    parser.add_argument("--sitemap", required=True)
    parser.add_argument("--today", help="ISO date override (tests)")
    args = parser.parse_args(argv)

    feed = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    today = date.fromisoformat(args.today) if args.today else date.today()
    direct, staff, trans = classify(feed.get("jobs") or [], today)
    if not direct:
        raise SystemExit("no direct-entry detective routes classified; refusing")

    detective_path = Path(args.detective)
    page = detective_path.read_text(encoding="utf-8")
    page = replace_region(page, "t9-detective-vacancies",
                          detective_region(feed, direct, staff, trans),
                          detective_path)
    page = replace_region(page, "t9-detective-ranks",
                          ranks_region(feed, today), detective_path)
    detective_path.write_text(page, encoding="utf-8")

    joining_path = Path(args.joining)
    page = joining_path.read_text(encoding="utf-8")
    page = replace_region(page, "t9-joining-detective-vacancies",
                          joining_region(feed, direct), joining_path)
    joining_path.write_text(page, encoding="utf-8")

    sitemap_path = Path(args.sitemap)
    sitemap = bump_sitemap(
        sitemap_path.read_text(encoding="utf-8"),
        ["https://triple9careers.co.uk/how-to-become-a-detective/",
         "https://triple9careers.co.uk/how-to-join-the-police/"],
        today,
    )
    sitemap_path.write_text(sitemap, encoding="utf-8")
    print(f"detective snapshot: {len(direct)} direct, {len(staff)} staff, "
          f"{len(trans)} transferee/rejoiner")
    return 0


if __name__ == "__main__":
    sys.exit(main())
