"""Shared plumbing for the Phase 3 police adapters (EngageATS, Oracle HCM).

Classification is NOT re-implemented here: tal._classify (Phase 1 widening,
11 Dec 2026) is the single taxonomy for police boards, so a title means the
same thing on every platform. This module only adds the HTTP client
(exact-host HTTPS, robots honoured, pacing, size caps, no redirects) and
small honest-field helpers (closing dates, pay) shared by the adapters.
"""
from collections import namedtuple
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import re
import time
from urllib.parse import urlsplit, urlunsplit

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:  # Permit callers to report failure rather than crash on import.
    requests = None
    BeautifulSoup = None


def _load_tal():
    spec = importlib.util.spec_from_file_location(
        "triple9_tal_for_common", Path(__file__).resolve().parent / "tal.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tal = _load_tal()
classify = tal._classify
parse_closes_text = tal._parse_closes_text
clean = tal._clean

USER_AGENT = "Triple9CareersVacancyCollector/1.0"
TIMEOUT = (10, 60)
MIN_DELAY = 10.0
MAX_BYTES = 3_000_000


class SourceError(Exception):
    pass


Tenant = namedtuple("Tenant", ("key", "host", "source", "org", "region"))


class Client:
    """One tenant host. Robots first; a 404 robots.txt means no restrictions
    are published (Oracle HCM hosts serve none -- verified 11 Dec 2026),
    any other failure is fatal for that tenant rather than assumed away."""

    def __init__(self, host, session=None, sleep=time.sleep):
        self.host = host
        self.session = session if session is not None else requests.Session()
        self.sleep = sleep
        self.last = None
        self.rules = []
        self.delay = MIN_DELAY
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _check_url(self, url):
        if not isinstance(url, str) or not url or any(ord(c) < 32 for c in url):
            raise SourceError("unsafe URL")
        try:
            p = urlsplit(url)
            port = p.port
        except ValueError as exc:
            raise SourceError("malformed URL") from exc
        if (p.scheme.lower() != "https" or p.hostname != self.host
                or p.username or p.password or port not in (None, 443)
                or "\\" in p.path):
            raise SourceError("unsafe URL host or scheme")
        return urlunsplit(("https", self.host, p.path, p.query, ""))

    def _pace(self):
        if self.last is not None:
            wait = self.delay - (time.monotonic() - self.last)
            if wait > 0:
                self.sleep(wait)
        self.last = time.monotonic()

    def _request(self, method, url, *, robots=False, data=None, headers=None):
        url = self._check_url(url)
        if not robots and not tal._allowed(url, self.rules):
            raise SourceError("robots.txt disallows requested URL")
        self._pace()
        try:
            if method == "POST":
                response = self.session.post(url, data=data, headers=headers,
                                             timeout=TIMEOUT, allow_redirects=False)
            else:
                response = self.session.get(url, headers=headers,
                                            timeout=TIMEOUT, allow_redirects=False)
        except Exception as exc:
            raise SourceError("network error: %s" % type(exc).__name__) from exc
        if len(response.content) > MAX_BYTES:
            raise SourceError("response too large")
        return response

    def init_robots(self):
        response = self._request("GET", "https://%s/robots.txt" % self.host, robots=True)
        if response.status_code == 404:
            self.rules, self.delay = [], MIN_DELAY
            return
        if response.status_code != 200:
            raise SourceError("robots.txt HTTP %s; permission unknown" % response.status_code)
        # EngageATS robots.txt carries a UTF-8 BOM and no charset header,
        # so response.text mojibakes it; decode bytes explicitly.
        text = response.content.decode("utf-8-sig", errors="replace")
        self.rules, self.delay = tal._robots_rules(text)
        self.delay = max(MIN_DELAY, self.delay)

    def get(self, url, accept="text/html, text/plain;q=0.9"):
        response = self._request("GET", url, headers={"Accept": accept})
        if response.status_code != 200:
            raise SourceError("HTTP %s for %s" % (response.status_code, urlsplit(url).path))
        return response

    def post(self, url, data):
        response = self._request("POST", url, data=data,
                                 headers={"X-Requested-With": "XMLHttpRequest"})
        if response.status_code != 200:
            raise SourceError("HTTP %s for %s" % (response.status_code, urlsplit(url).path))
        return response


def now_stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def today():
    return datetime.now(timezone.utc).date()


def closes_label(parsed):
    return "Closes " + parsed.strftime("%-d %b %Y")


_PAY_RANGE = re.compile(
    r"(?:starting\s+salary|salary|pay)\b[^£]{0,40}?"
    r"(£\d{1,3}(?:,\s?\d{3})*(?:\.\d{2})?(?!\d|\.\d|[kK]\b))\s*(?:-|–|—|to)\s*(£?\d{1,3}(?:,\s?\d{3})*(?:\.\d{2})?(?!\d|\.\d|[kK]\b))", re.I)
_PAY_RISING = re.compile(
    r"(?:starting\s+salary|salary)\b[^£]{0,40}?(£\d{1,3}(?:,\s?\d{3})*)[^£]{0,90}?"
    r"\bup to\s+(£\d{1,3}(?:,\s?\d{3})*)", re.I)
_PAY_SINGLE = re.compile(
    r"(?:starting\s+salary|salary|pay)\b[^£]{0,40}?(£\d{1,3}(?:,\s?\d{3})*(?:\.\d{2})?(?!\d|\.\d|[kK]\b))", re.I)


def pay_from_text(text):
    """Publish pay only when the advert states a £ figure next to a salary
    label; never invent one. Returns 'See advert' otherwise."""
    text = clean(text)
    for pattern in (_PAY_RANGE, _PAY_RISING):
        match = pattern.search(text)
        if match:
            low, high = match.group(1), match.group(2)
            if not high.startswith("£"):
                high = "£" + high
            return "%s - %s" % (low.replace(" ", ""), high.replace(" ", ""))
    match = _PAY_SINGLE.search(text)
    if match:
        return match.group(1).replace(" ", "")
    return "See advert"


def place_label(value, fallback):
    place = clean(re.sub(r"<[^>]+>", " ", str(value or "")))
    place = re.sub(r",?\s*United Kingdom$", "", place).strip(" ,")
    if not place or len(place) > 120 or place.casefold() in ("united kingdom", "uk"):
        return fallback
    return place


def build_job(classified, tenant, title, place, pay, closes, url, source_job_id):
    job = {"cat": classified["cat"], "title": clean(title), "org": tenant.org,
           "place": place, "pay": pay, "closes": closes, "url": url,
           "region": tenant.region, "source": tenant.source,
           "sourceJobId": str(source_job_id), "lastCheckedAt": now_stamp()}
    if "ptype" in classified:
        job["ptype"] = classified["ptype"]
    if "entry" in classified:
        job["entry"] = classified["entry"]
    return job


# Internal-only adverts that share external boards: promotion processes and
# force-officers-only schemes are not external vacancies. (tal._classify
# deliberately does not decide this; the Phase 3 boards mix them in.)
INTERNAL_TITLE = re.compile(
    r"\bpromotion process\b|\binternal(?:ly)?\s+only\b"
    r"|\((?:[A-Z]{2,}\s+)?officers?\s+only\)", re.I)
