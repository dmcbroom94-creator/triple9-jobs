#!/usr/bin/env python3
"""Refresh the static snapshot on /leaving-police-civilian-jobs/ from jobs.json.

Uses the page's exact JS filter/sort/card template so the no-JS/Google
snapshot can never drift from what the page renders live. Idempotent:
running it twice on the same feed changes nothing the second time.
Fails loudly (non-zero, no writes) if the page markers are missing, so a
redesign cannot silently break the daily refresh.
"""
import argparse
import datetime
import html
import json
import pathlib
import re
import sys

CLIN = re.compile(
    r"consultant|doctor|nurse|nursing|matron|midwif|clinical|sister/charge|"
    r"pharmac|radiograph|therapist|surgeon|anaesthet|physician|dentist", re.I)
HOURS = {"mf": "Monday–Friday", "flex": "Flexible / hybrid",
         "shift": "Shift pattern", "oncall": "On-call element"}


def max_pay(job):
    nums = [int(m.replace(",", ""))
            for m in re.findall(r"£\s*([\d,]{4,})", job.get("pay") or "")]
    return max([0, job.get("pmax") or 0] + nums)


def qualifies(job):
    areas = job.get("areas") or []
    return (job.get("cat") == "civilian"
            and not CLIN.search(job.get("title") or "")
            and not re.search(r"police|constabulary", job.get("org") or "", re.I)
            and (not (len(areas) == 1 and areas[0] == "medical")
                 or re.search(r"emergency preparedness|resilience",
                              job.get("title") or "", re.I))
            and max_pay(job) >= 40000)


def esc(value):
    return (str(value if value is not None else "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def card(job):
    return (f'<article class="job"><div class="job-top"><h3>{esc(job["title"])}</h3>'
            f'<span class="pay">{esc(job.get("pay") or "See advert")}</span></div>'
            f'<p class="meta"><strong>{esc(job["org"])}</strong> · '
            f'{esc(job.get("place") or "See advert")}</p>'
            f'<p class="meta">{HOURS.get(job.get("hours"), "See advert for hours")} · '
            f'{esc(job.get("closes") or "See advert")}</p>'
            f'<p><a class="btn small" href="{esc(job["url"])}" rel="noopener">'
            f'View advert</a></p></article>')


def refresh_page(page, feed):
    jobs = [j for j in feed["jobs"] if qualifies(j)]
    jobs.sort(key=lambda j: (0 if j.get("hours") in ("mf", "flex") else 1,
                             -max_pay(j)))
    n = len(jobs)
    updated = feed["updated"]

    line = (f'<p class="updated" id="feed-updated">Snapshot from the Triple 9 '
            f'live jobs feed, updated {esc(updated)}. {n} qualifying £40k+ '
            f'civilian roles. This list refreshes from the feed when the '
            f'page loads.</p>')
    page, count = re.subn(
        r'<p class="updated" id="feed-updated">Snapshot from the Triple 9 '
        r'live jobs feed, updated [^<]*</p>', line, page)
    if count != 1:
        raise ValueError("snapshot date line marker not found exactly once")

    def _copy(match):
        suffix = match.groupdict().get("suffix") or ""
        still = match.groupdict().get("still") or ""
        return (f"Right now that {still}leaves {n} genuine options{suffix}. "
                f"We would rather show you those than pad the page with "
                f"consultant posts.")
    page, count = re.subn(
        r"(?:That means the list is sometimes short\. We would rather show you "
        r"\w+ genuine options than pad the page with consultant posts\.|"
        r"Right now that (?P<still>still )?leaves \d+ genuine options"
        r"(?P<suffix> across [^.]+)?\. We would rather "
        r"show you those than pad the page with consultant posts\.)",
        _copy, page)
    if count != 1:
        raise ValueError("genuine-options copy marker not found exactly once")

    start_marker = '<div id="job-list">'
    end_marker = '</div>\n<p><a class="btn" href="/jobs-for-ex-police/">'
    if page.count(start_marker) != 1 or page.count(end_marker) != 1:
        raise ValueError("job-list markers not found exactly once")
    start = page.index(start_marker) + len(start_marker)
    end = page.index(end_marker, start)
    page = page[:start] + "\n".join(card(j) for j in jobs) + page[end:]
    return page, n


def refresh_sitemap(sitemap, feed):
    try:
        date = datetime.datetime.strptime(
            feed["updated"], "%d %b %Y").date().isoformat()
    except (KeyError, ValueError):
        return sitemap
    pattern = (r"(<loc>https://triple9careers\.co\.uk/"
               r"leaving-police-civilian-jobs/</loc><lastmod>)[^<]*(</lastmod>)")
    new, count = re.subn(pattern, r"\g<1>" + date + r"\g<2>", sitemap)
    if count != 1:
        raise ValueError("sitemap leaving-page entry not found exactly once")
    return new


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", required=True)
    parser.add_argument("--page", required=True)
    parser.add_argument("--sitemap")
    args = parser.parse_args(argv)
    try:
        feed = json.loads(pathlib.Path(args.feed).read_text(encoding="utf-8"))
        if not isinstance(feed.get("jobs"), list) or not feed.get("updated"):
            raise ValueError("feed missing jobs/updated")
        page_path = pathlib.Path(args.page)
        new_page, n = refresh_page(page_path.read_text(encoding="utf-8"), feed)
        new_sitemap = None
        if args.sitemap:
            new_sitemap = refresh_sitemap(
                pathlib.Path(args.sitemap).read_text(encoding="utf-8"), feed)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"leaving snapshot refresh failed: {exc}", file=sys.stderr)
        return 1
    # Write only after every transform succeeded.
    page_path.write_text(new_page, encoding="utf-8")
    if new_sitemap is not None:
        pathlib.Path(args.sitemap).write_text(new_sitemap, encoding="utf-8")
    print(f"leaving snapshot refreshed: {n} qualifying roles, "
          f"feed updated {feed['updated']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
