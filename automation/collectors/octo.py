"""Read-only Octo (Blue Octopus) collector: City of London Police
(Phase 4, 11 Dec 2026). See _police_common for the shared contract.

Verified live 11 Dec 2026 (plain HTTP, collector user-agent):
- The force careers page (careers.cityoflondon.police.uk/vacancies, no
  robots.txt published) is a JS shell whose own script calls the public
  JSON API on octoapi.blueoctopus.co.uk (also no robots.txt, 404):
    GET /api/GetVacancies?...&companyId=2460&...  -> [ {Id, VacancyTitle,
        AdvertisedLocation, ExpiryDate, AdvertisedSalary, ...}, ... ]
    GET /api/GetVacancyByCompany?vacancyid=<id>&companyId=2460&...
        -> {Id, VacancyTitle, AdvertisementText, AdvertisedSalary,
            AdvertisedLocation, JobTypes, ExpiryDate,
            DisableApplicationFeature, ApplicationUrl, Documents}
  Field names are exactly those the careers page script reads.
- On 11 Dec 2026 the listing returned [] (no live vacancies; syndicated
  copies of November adverts were stale), so the adapter was dry-run
  against an empty board and unit-tested against the documented shape.
- Applications live on cityoflondon-police.octo-firstclass.co.uk, whose
  robots.txt is "User-agent: * / Disallow: /" (only LinkedInBot may fetch
  jobpost pages). This collector therefore NEVER fetches that host; the
  ApplicationUrl is published for human applicants only, and openness is
  evidenced by the API detail (DisableApplicationFeature explicitly
  false + a future ExpiryDate), not by fetching the apply page.
- Transient HTTP 500s observed 11 Dec 2026 (recovered within a
  minute); a failed scan reports success=False and closes nothing.
- Closure = absence from a complete listing scan (pagination walked
  until a short page), never detail-page reachability.
"""
from collections import namedtuple
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import quote, urlsplit


def _load_common():
    spec = importlib.util.spec_from_file_location(
        "triple9_police_common_octo",
        Path(__file__).resolve().parent / "_police_common.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


common = _load_common()
SourceError = common.SourceError
BeautifulSoup = common.BeautifulSoup
requests = common.requests

_OctoTenant = namedtuple(
    "_OctoTenant", ("key", "api_host", "apply_host", "source", "org",
                    "region", "company_id", "place"))
TENANTS = {
    "cityoflondon": _OctoTenant(
        "cityoflondon", "octoapi.blueoctopus.co.uk",
        "cityoflondon-police.octo-firstclass.co.uk", "cityoflondon_octo",
        "City of London Police", "lon", "2460", "City of London"),
}
PAGE_SIZE = 100
MAX_PAGES = 10
MAX_DETAIL_REQUESTS = 100
_APPLY_RE = re.compile(r"^/candidates/c/applicationform/jobpost/(\d+)/?$")


def _apply_id(url, tenant):
    try:
        p = urlsplit(url)
    except (ValueError, AttributeError):
        return None
    if p.scheme.lower() != "https" or p.hostname != tenant.apply_host or p.query:
        return None
    match = _APPLY_RE.match(p.path)
    return match.group(1) if match else None


def _listing_url(tenant, page):
    # The exact query the force careers page script sends (page varies).
    return ("https://%s/api/GetVacancies?location=&keyword=&page=%d"
            "&pageSize=%d&orderBy=1&companyId=%s&managedbytype=0"
            "&locationsearchtype=1&keywordsearchtype=1"
            % (tenant.api_host, page, PAGE_SIZE, tenant.company_id))


def _detail_url(tenant, vacancy_id):
    return ("https://%s/api/GetVacancyByCompany?vacancyid=%s&companyId=%s"
            "&blueoctopuscouk=false&rmName=%s"
            % (tenant.api_host, vacancy_id, tenant.company_id,
               quote("External CoLP Careers Site")))


def _json_list(response):
    try:
        payload = json.loads(response.text)
    except ValueError as exc:
        raise SourceError("unrecognised Octo listing response") from exc
    if not isinstance(payload, list):
        raise SourceError("unrecognised Octo listing response")
    return payload


def _entry_id(entry):
    value = entry.get("Id") if isinstance(entry, dict) else None
    if isinstance(value, bool) or value is None:
        return None
    text = str(value).strip()
    return text if text.isdigit() else None


def _parse_expiry(value):
    """ExpiryDate as the careers script feeds it to JS Date: ISO-like.
    Returns a date, None for absent, raises on malformed."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if not isinstance(value, str):
        raise SourceError("malformed ExpiryDate")
    text = value.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:26].rstrip("Z"), fmt).date()
        except ValueError:
            continue
    parsed = common.parse_closes_text(text)
    if parsed is not None:
        return parsed.date()
    raise SourceError("malformed ExpiryDate")


def _closes_label(expiry):
    if expiry is None:
        return "Open – see advert"
    if expiry < common.today():
        return None  # Listed but past its expiry: not open.
    return "Closes " + expiry.strftime("%-d %b %Y")


def _detail(payload, tenant, expected_id, expected_title):
    if not isinstance(payload, dict):
        raise SourceError("unrecognised Octo detail response")
    if _entry_id(payload) != expected_id:
        raise SourceError("detail identity mismatch")
    title = common.clean(payload.get("VacancyTitle"))
    if not title or title.casefold() != expected_title.casefold():
        raise SourceError("detail title mismatch")
    # Positive evidence the advert is open: the careers page hides its
    # Apply button exactly when this flag is true, so require it to be
    # explicitly false rather than absent/unknown.
    if payload.get("DisableApplicationFeature") is not False:
        return None
    apply_url = payload.get("ApplicationUrl") or ""
    if _apply_id(apply_url, tenant) != expected_id:
        raise SourceError("detail ApplicationUrl does not match tenant pattern")
    advert_html = payload.get("AdvertisementText") or ""
    text = common.clean(BeautifulSoup(str(advert_html), "html.parser").get_text(" "))
    salary = common.clean(payload.get("AdvertisedSalary"))
    pay = (common.pay_from_text("Salary: " + salary) if "£" in salary
           else common.pay_from_text(text))
    return {"title": title, "text": text, "url": apply_url,
            "expiry": _parse_expiry(payload.get("ExpiryDate")),
            "place": common.place_label(payload.get("AdvertisedLocation"),
                                        tenant.place),
            "pay": pay}


def _scan_tenant(tenant, existing_urls, session, sleep):
    source = {"id": tenant.source, "success": False, "jobs": [], "error": ""}
    closed = []
    try:
        client = common.Client(tenant.api_host, session=session, sleep=sleep)
        client.init_robots()
        seen = {}
        for page in range(1, MAX_PAGES + 1):
            rows = _json_list(client.get(
                _listing_url(tenant, page), accept="application/json"))
            for entry in rows:
                vacancy_id = _entry_id(entry)
                title = common.clean(entry.get("VacancyTitle")) \
                    if isinstance(entry, dict) else ""
                if vacancy_id is None or not title:
                    raise SourceError("listing row without id/title")
                if vacancy_id in seen and seen[vacancy_id] != title:
                    raise SourceError("conflicting duplicate vacancy")
                seen[vacancy_id] = title
            if len(rows) < PAGE_SIZE:
                break
        else:
            raise SourceError("listing pagination limit reached; scan incomplete")
        jobs = []
        details = 0
        for vacancy_id, title in seen.items():
            if common.INTERNAL_TITLE.search(title):
                continue
            if not common.classify(title):
                continue
            if details >= MAX_DETAIL_REQUESTS:
                raise SourceError("detail request limit reached; scan incomplete")
            details += 1
            try:
                payload = json.loads(client.get(
                    _detail_url(tenant, vacancy_id),
                    accept="application/json").text)
            except ValueError as exc:
                raise SourceError("unrecognised Octo detail response") from exc
            detail = _detail(payload, tenant, vacancy_id, title)
            if detail is None:
                continue  # Applications disabled: not open.
            classified = common.classify(detail["title"], detail["text"])
            if not classified:
                continue
            closes = _closes_label(detail["expiry"])
            if closes is None:
                continue
            jobs.append(common.build_job(
                classified, tenant, detail["title"], detail["place"],
                detail["pay"], closes, detail["url"], vacancy_id))
        for old_url in existing_urls:
            old_id = _apply_id(old_url, tenant)
            if old_id is not None and old_id not in seen:
                closed.append(old_url)
        source.update(success=True, jobs=jobs, error="")
    except Exception as exc:
        source["error"] = common.clean(str(exc))[:400] or type(exc).__name__
        source["jobs"] = []
        closed = []
    return source, closed


def run(existing_jobs=(), *, tenants=None, session=None, sleep=time.sleep):
    wanted = tuple(tenants) if tenants is not None else tuple(TENANTS)
    unknown = [t for t in wanted if t not in TENANTS]
    if unknown:
        raise ValueError("unknown tenant: " + ", ".join(unknown))
    if existing_jobs is None:
        existing_jobs = ()
    by_host = {}
    for item in existing_jobs:
        old_url = item.get("url", "") if isinstance(item, dict) else item
        try:
            host = urlsplit(old_url).hostname
        except (ValueError, AttributeError, TypeError):
            continue
        by_host.setdefault(host, []).append(old_url)
    if requests is None or BeautifulSoup is None:
        return {"sources": [{"id": TENANTS[k].source, "success": False, "jobs": [],
                             "error": "missing dependency: requests and beautifulsoup4 required"}
                            for k in wanted],
                "closed_urls": []}
    results = []
    for key in wanted:
        tenant = TENANTS[key]
        results.append(_scan_tenant(
            tenant, by_host.get(tenant.apply_host, []), session, sleep))
    closed = []
    for _, tenant_closed in results:
        closed.extend(tenant_closed)
    return {"sources": [s for s, _ in results],
            "closed_urls": list(dict.fromkeys(closed))}
