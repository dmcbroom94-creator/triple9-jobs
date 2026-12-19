"""Read-only Adzuna Jobs API adapter (pilot). See automation/README.md before use.

Free self-serve API (developer.adzuna.com): app_id + app_key passed as query
parameters. No credentials are stored here; keys come from the ADZUNA_APP_ID
and ADZUNA_APP_KEY environment variables (GitHub Actions secrets in
production). Without keys the adapter reports a failed source and makes no
requests. No third-party Python packages, persistence, or publication.

Terms (checked 7 Dec 2026): rate limits 25 calls/minute, 250/day, 1000/week,
2500/month; results_per_page is silently capped at 50. Displayed adverts
must be labelled "Jobs by Adzuna" with a link to adzuna.co.uk, and any
salary estimate must be labelled "Adzuna Jobsworth". The free tier's
commercial-use terms are ambiguous for an ongoing commercial job board --
trial use beyond a 14-day validation period may need Adzuna's written
consent -- so confirm with Adzuna before production use. The API returns
only a 500-character description snippet and no closing date, so adverts are
included with closes "See advert" and only when created within the last
14 days; they are not re-verified after first collection. Predicted salaries
are never published as the job's pay.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

API = "https://api.adzuna.com/v1/api/jobs/gb/search"
HOSTS = {"www.adzuna.co.uk", "adzuna.co.uk"}
PAGE_SIZE = 50
MAX_AGE_DAYS = 14
MAX_SEARCHES = 15
MAX_RESULTS = 300
TIMEOUT = 15
MAX_BYTES = 3_000_000
MIN_INTERVAL = 2.5  # Adzuna allows 25 calls/minute; stay well inside it.
MAX_CALLS = 15

# Pilot keyword searches: (source slug, API query, title filter, site areas).
# Areas use the site's canonical area values (see site/index.html AREAS).
SEARCHES = (
    ("security-officer", "security officer",
     re.compile(r"\bsecurity officer\b"), ["security"]),
    ("hgv-driver", "HGV driver",
     re.compile(r"\b(?:hgv|lgv) driver\b"), ["transport"]),
    ("control-room", "control room operator",
     re.compile(r"\bcontrol room\b"), ["operations"]),
    ("dispatcher", "dispatcher",
     re.compile(r"\bdispatcher\b"), ["operations"]),
    ("facilities", "facilities assistant",
     re.compile(r"\bfacilities\b"), ["operations"]),
    ("health-safety", "health and safety officer",
     re.compile(r"\bhealth (?:and|&) safety\b"), ["safety"]),
    ("paramedic", "paramedic",
     re.compile(r"\bparamedic\b"), ["medical"]),
    ("event-paramedic", "event paramedic",
     re.compile(r"\bevent paramedic\b"), ["medical"]),
    ("student-paramedic", "student paramedic",
     re.compile(r"\b(?:student|trainee) paramedic\b|\bparamedic apprentice\b"), ["medical"]),
    ("ambulance-care-assistant", "ambulance care assistant",
     re.compile(r"\bambulance care assistant\b"), ["medical"]),
    ("emergency-care-assistant", "emergency care assistant",
     re.compile(r"\bemergency care assistant\b"), ["medical"]),
    # Network Rail civilian roles (not British Transport Police). These
    # searches are employer-filtered in _scan_search: only adverts whose
    # employer is exactly Network Rail are emitted, as civilian transport
    # jobs for the Leaving / rail pages -- never police / Other forces.
    ("network-rail-signaller", "Network Rail signaller",
     re.compile(r"\b(?:signaller|crossing keeper)\b"),
     ["transport", "operations"]),
    ("network-rail-operations", "Network Rail controller operations",
     re.compile(r"\b(?:controller|operations supervisor|incident officer|"
                r"route control|duty officer)\b"),
     ["transport", "operations"]),
    ("network-rail-station-maintenance",
     "Network Rail station customer service maintenance operative",
     re.compile(r"\b(?:customer service|station (?:assistant|staff|team)|"
                r"maintenance operative|track operative|"
                r"overhead line operative|points fitter)\b"),
     ["transport", "customer", "operations"]),
    ("network-rail-security-safety", "Network Rail security safety officer",
     re.compile(r"\b(?:security officer|community safety|"
                r"health (?:and|&) safety|risk (?:and|&) assurance)\b"),
     ["transport", "security", "safety"]),
)
# Employer-exact searches: slug -> accepted employer display names.
EMPLOYER_FILTERS = {
    slug: {"network rail", "network rail limited"}
    for slug, _query, _filter, _areas in SEARCHES
    if slug.startswith("network-rail-")
}
_EXCLUDE = re.compile(
    r"\b(?:volunteer|intern(?:ship)?|apprentice(?:ship)?|manager|director|"
    r"administrator|secretary|recruiter|head of)\b")
# Trainee paramedics are real posts (owner decision 7 Dec 2026): the shared
# "apprentice" exclusion in _EXCLUDE must not drop them. Narrow to titles
# that are paramedic posts with a training word, in either order.
_PARAMEDIC_TRAINEE = re.compile(
    r"\bparamedic\b.*\b(?:student|trainee|apprentice)\b|"
    r"\b(?:student|trainee|apprentice)\b.*\bparamedic\b")
_POOL = re.compile(
    r"\b(?:holding pool|talent pool|expression of interest|"
    r"register (?:your )?interest)\b")


class SourceError(Exception):
    """Source was incomplete, changed structure, or could not be verified."""


def _clean(text):
    return " ".join((text or "").split())


def _advert_url(url):
    """Normalise an Adzuna landing URL to HTTPS and validate its shape."""
    if not isinstance(url, str):
        return None
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    if u.scheme == "http":
        u = u._replace(scheme="https")
    if u.scheme != "https" or u.hostname not in HOSTS or u.username or u.password:
        return None
    if not re.fullmatch(r"/jobs/land/ad/\d+/?", u.path):
        return None
    return urllib.parse.urlunsplit(u)


def _pay(result):
    """Advertiser salary only; predicted (Jobsworth) figures are never shown."""
    predicted = str(result.get("salary_is_predicted", "0"))
    if predicted not in ("0", ""):
        return "See advert"
    low, high = result.get("salary_min"), result.get("salary_max")
    if isinstance(low, (int, float)) and isinstance(high, (int, float)):
        return "£{:,.0f} to £{:,.0f} a year".format(low, high)
    if isinstance(low, (int, float)):
        return "£{:,.0f} a year".format(low)
    return "See advert"


def _recent(created, now):
    if not isinstance(created, str):
        return False
    try:
        when = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError:
        return False
    if when.tzinfo is None:
        return False
    return (now - when).days <= MAX_AGE_DAYS and when <= now


def _job(result, slug, areas, now):
    """Map one Adzuna result to a feed job, or return None to skip it."""
    ident = result.get("id")
    if not isinstance(ident, (str, int)) or not str(ident).isdigit():
        raise SourceError("advert has no numeric id")
    ident = str(int(ident))
    title = _clean(result.get("title"))
    if not title:
        raise SourceError("advert has no title")
    company = result.get("company") or {}
    org = _clean(company.get("display_name")) if isinstance(company, dict) else ""
    if not org:
        raise SourceError("advert has no employer name")
    location = result.get("location") or {}
    place = _clean(location.get("display_name")) if isinstance(location, dict) else ""
    url = _advert_url(result.get("redirect_url"))
    if url is None:
        raise SourceError("advert has no official Adzuna landing URL")
    return {
        # Medical searches (paramedic/ECA/ACA) are Ambulance & medical
        # jobs, never Civilian.
        "cat": "ambulance" if "medical" in areas else "civilian",
        "title": title, "org": org,
        "place": place or "UK", "pay": _pay(result), "closes": "See advert",
        "url": url, "region": "uk", "source": "adzuna_" + slug,
        "sourceJobId": ident,
        "lastCheckedAt": now.isoformat().replace("+00:00", "Z"),
        "areas": list(areas),
    }


class HTTP:
    def __init__(self, app_id, app_key):
        self.app_id = app_id
        self.app_key = app_key
        self.last_request = 0.0

    def __call__(self, url):
        delay = MIN_INTERVAL - (time.monotonic() - self.last_request)
        if delay > 0:
            time.sleep(delay)
        self.last_request = time.monotonic()
        req = urllib.request.Request(url, headers={
            "User-Agent": "Triple9Careers-Adzuna/1.0 (official API; read-only)",
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                if response.status != 200:
                    raise SourceError("Adzuna API returned HTTP %d" % response.status)
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise SourceError("response exceeded size limit")
                return body
        except urllib.error.HTTPError as exc:
            # Never include exception text: it may contain the request URL,
            # which carries the API key as a query parameter.
            raise SourceError("Adzuna API returned HTTP %d" % exc.code) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise SourceError("network/HTTP failure") from None


def _search_url(app_id, app_key, query, page=1):
    # Keys travel as query parameters by Adzuna's design; this URL is never
    # logged, stored, or included in any error message.
    return API + "/" + str(page) + "?" + urllib.parse.urlencode({
        "app_id": app_id, "app_key": app_key, "results_per_page": PAGE_SIZE,
        "what": query, "sort_by": "date", "content-type": "application/json",
    })


def _scan_search(http, slug, query, title_filter, areas, now, seen):
    source_id = "adzuna_" + slug
    source = {"id": source_id, "success": False, "jobs": [], "error": ""}
    try:
        raw = http(_search_url(http.app_id, http.app_key, query))
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            raise SourceError("invalid Adzuna JSON") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise SourceError("unexpected Adzuna response shape")
        problems = []
        for result in payload["results"]:
            if not isinstance(result, dict):
                problems.append("non-object result")
                continue
            try:
                title = _clean(result.get("title"))
                if not title or _POOL.search(title.casefold()):
                    continue
                # Trainee paramedics are real posts (owner decision 7 Dec
                # 2026): the shared "apprentice" exclusion must not drop them.
                if _EXCLUDE.search(title.casefold()) and not _PARAMEDIC_TRAINEE.search(title.casefold()):
                    continue
                if not title_filter.search(title.casefold()):
                    continue
                accepted = EMPLOYER_FILTERS.get(slug)
                if accepted is not None:
                    company = result.get("company") or {}
                    org = _clean(company.get("display_name")) \
                        if isinstance(company, dict) else ""
                    if org.casefold() not in accepted:
                        continue
                if not _recent(result.get("created"), now):
                    continue
                ident = str(result.get("id"))
                if ident in seen:
                    continue
                job = _job(result, slug, areas, now)
                seen.add(ident)
                source["jobs"].append(job)
            except SourceError as exc:
                problems.append(str(result.get("id")) + ": " + str(exc))
        if problems:
            raise SourceError("advert verification incomplete: " + "; ".join(problems[:5]))
        source["success"] = True
    except SourceError as exc:
        source["error"] = str(exc)
    return source


def run(*, fetch=None, app_id=None, app_key=None, now=None):
    """Return source statuses and verified civilian jobs.

    Keys come from arguments or ADZUNA_APP_ID / ADZUNA_APP_KEY. Without keys
    no request is made. Inject fetch for tests; fetch must accept a URL and
    return raw JSON bytes.
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    if app_id is None:
        app_id = os.environ.get("ADZUNA_APP_ID") or ""
    if app_key is None:
        app_key = os.environ.get("ADZUNA_APP_KEY") or ""
    if not app_id or not app_key:
        return {"sources": [{"id": "adzuna", "success": False, "jobs": [],
                             "error": "Adzuna API credentials not configured "
                                      "(ADZUNA_APP_ID / ADZUNA_APP_KEY)"}],
                "closed_urls": []}
    http = (_TestableHTTP(fetch, app_id, app_key) if fetch is not None
            else HTTP(app_id, app_key))
    sources, seen, calls = [], set(), 0
    for slug, query, title_filter, areas in SEARCHES:
        if calls >= MAX_CALLS:
            break
        calls += 1
        sources.append(_scan_search(http, slug, query, title_filter, areas, now, seen))
    total = sum(len(s["jobs"]) for s in sources)
    if total > MAX_RESULTS:
        for source in sources:
            source["error"] = "result limit exceeded"
            source["success"] = False
    return {"sources": sources, "closed_urls": []}


class _TestableHTTP:
    """Wraps an injected fetch callable with the production request pacing."""

    def __init__(self, fetch, app_id, app_key):
        self.fetch = fetch
        self.app_id = app_id
        self.app_key = app_key

    def __call__(self, url):
        return self.fetch(url)


def _dry_run():
    # No persistence or publication. Needs real credentials; without them it
    # reports the missing-credentials source and exits non-zero.
    result = run()
    total = sum(len(s["jobs"]) for s in result["sources"])
    print(json.dumps({"sources": [
        {"id": s["id"], "success": s["success"], "jobs": len(s["jobs"]),
         "error": s["error"]} for s in result["sources"]],
        "total_jobs": total}, indent=2))
    return 0 if total else 1


if __name__ == "__main__":
    import argparse
    arg = argparse.ArgumentParser(description="Adzuna Jobs API read-only evaluation")
    arg.add_argument("--live-dry-run", action="store_true",
                     help="run the pilot searches; no persistence or publication")
    args = arg.parse_args()
    if not args.live_dry_run:
        arg.error("explicit --live-dry-run required")
    raise SystemExit(_dry_run())
