"""Read-only Oracle HCM Recruiting (Candidate Experience) collector:
West Midlands Police, South Yorkshire Police, Civil Nuclear Constabulary
(Phase 3, 11 Dec 2026).

Verified live 11 Dec 2026 against the public JSON API (no auth):
- List: GET /hcmRestApi/resources/latest/recruitingCEJobRequisitions
  ?onlyData=true&expand=requisitionList.secondaryLocations
  &finder=findReqs;siteNumber=<site>,limit=100,offset=0
  -> items[0].TotalJobsCount + requisitionList[] (Id, Title, PrimaryLocation,
  PostedDate). West Midlands site WMP: 37 jobs. South Yorkshire CX_1: 10.
  CNC CX_1001 (officer) and CX_1 (staff): 0 each on 11 Dec 2026 -- the
  rolling AFO adverts were not live that day; both sites are scanned so
  officer and staff vacancies publish when they appear.
- Site validation: a wrong siteNumber silently returns another site's jobs,
  so recruitingCESites must name the expected force for this host AND the
  list response must echo the requested SiteNumber, else the tenant fails.
  (West Midlands' sites list names "West Midlands Police" as CX_1 while the
  public advert URLs use the WMP alias; the list echoes WMP back.)
- Detail: recruitingCEJobRequisitionDetails?expand=all&onlyData=true
  &finder=ById;Id="<id>",siteNumber=<site> -> Title, PrimaryLocation,
  ExternalDescriptionStr, ExternalPostedEndDate (structured closing date
  when published; prose "Closing date: ..." otherwise, else open-ended).
- Advert URL: /hcmUI/CandidateExperience/en/sites/<site>/job/<id>.
- robots.txt is 404 on all three hosts (no published restrictions).
- Closure = absence from the complete list scan for that site.
- CNC variant flooding guard: exact normalised title+place duplicates
  (same role re-posted per variant) collapse to one listing.
- South Yorkshire also appears on the shared Humberside & South Yorkshire
  Oleeo board (tal hpandsyp); runner.merge_feed drops the shared-label TAL
  duplicate when this adapter verifies the same title for South Yorkshire
  specifically, so transferees never double-list.
"""
from collections import namedtuple
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import quote, urlsplit


def _load_common():
    spec = importlib.util.spec_from_file_location(
        "triple9_police_common_oracle",
        Path(__file__).resolve().parent / "_police_common.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


common = _load_common()
SourceError = common.SourceError
BeautifulSoup = common.BeautifulSoup
requests = common.requests

_OracleTenant = namedtuple(
    "_OracleTenant", ("key", "host", "source", "org", "region", "sites",
                      "site_name", "place"))
TENANTS = {
    "westmidlands": _OracleTenant(
        "westmidlands", "ecwz.fa.em3.oraclecloud.com", "westmidlands_oracle",
        "West Midlands Police", "mid", ("WMP",), "West Midlands Police",
        "West Midlands"),
    "southyorkshire": _OracleTenant(
        "southyorkshire", "fa-exru-saasfaukgovprod1.fa.ocs.oraclecloud.com",
        "southyorkshire_oracle", "South Yorkshire Police", "ne", ("CX_1",),
        "South Yorkshire Police", "South Yorkshire"),
    "cnc": _OracleTenant(
        "cnc", "fa-euhj-saasfaukgovprod1.fa.ocs.oraclecloud.com", "cnc_oracle",
        "Civil Nuclear Constabulary", "uk", ("CX_1001", "CX_1"),
        "CNC Police Officer", "See advert"),
}
PAGE_SIZE = 100
MAX_PAGES = 10
MAX_DETAIL_REQUESTS = 150
_ADVERT_RE = re.compile(
    r"^/hcmUI/CandidateExperience/en/sites/([A-Za-z0-9_]+)/job/(\d+)/?$")
_INTERNAL_TITLE = common.INTERNAL_TITLE


def _advert_parts(url, tenant):
    try:
        p = urlsplit(url)
    except (ValueError, AttributeError):
        return None
    if p.scheme.lower() != "https" or p.hostname != tenant.host:
        return None
    match = _ADVERT_RE.match(p.path)
    if not match or match.group(1) not in tenant.sites:
        return None
    return match.group(1), match.group(2)


def _json(client, url):
    response = client.get(url, accept="application/json")
    try:
        return json.loads(response.text)
    except ValueError as exc:
        raise SourceError("unrecognised Oracle JSON response") from exc


def _validate_site(client, tenant):
    data = _json(client, "https://%s/hcmRestApi/resources/latest/recruitingCESites"
                         "?onlyData=true" % tenant.host)
    names = [item.get("SiteName") for item in data.get("items", [])
             if isinstance(item, dict)]
    if tenant.site_name not in names:
        raise SourceError("Oracle site validation failed: %s not on host"
                          % tenant.site_name)


def _list_site(client, tenant, site):
    rows, total, offset = [], None, 0
    for _ in range(MAX_PAGES):
        url = ("https://%s/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
               "?onlyData=true&expand=requisitionList.secondaryLocations"
               "&finder=findReqs;siteNumber=%s,limit=%d,offset=%d"
               % (tenant.host, quote(site, safe=""), PAGE_SIZE, offset))
        data = _json(client, url)
        items = data.get("items") or []
        if len(items) != 1 or not isinstance(items[0], dict):
            raise SourceError("unrecognised Oracle list response")
        item = items[0]
        if item.get("SiteNumber") != site:
            raise SourceError("Oracle returned a different site than requested")
        page_total = item.get("TotalJobsCount")
        page_rows = item.get("requisitionList")
        if not isinstance(page_total, int) or not isinstance(page_rows, list):
            raise SourceError("unrecognised Oracle list response")
        if total is None:
            total = page_total
        elif page_total != total:
            raise SourceError("changing Oracle job count during scan")
        rows.extend(page_rows)
        offset += len(page_rows)
        if offset >= total:
            break
        if not page_rows:
            raise SourceError("incomplete Oracle list scan")
    if total is None or len(rows) != total:
        raise SourceError("incomplete Oracle list scan: %d of %s" % (len(rows), total))
    seen = {}
    for row in rows:
        job_id, title = str(row.get("Id") or ""), common.clean(row.get("Title"))
        if not job_id.isdigit() or not title:
            raise SourceError("malformed Oracle list row")
        if job_id in seen and seen[job_id]["title"] != title:
            raise SourceError("conflicting duplicate requisition")
        seen[job_id] = {"id": job_id, "title": title, "site": site,
                        "place": row.get("PrimaryLocation") or ""}
    if len(seen) != total:
        raise SourceError("duplicate requisitions in Oracle list")
    return seen


def _detail(client, tenant, entry):
    url = ("https://%s/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
           "?expand=all&onlyData=true&finder=ById;Id=\"%s\",siteNumber=%s"
           % (tenant.host, entry["id"], quote(entry["site"], safe="")))
    data = _json(client, url)
    items = data.get("items") or []
    if len(items) != 1 or not isinstance(items[0], dict):
        raise SourceError("unrecognised Oracle detail response")
    item = items[0]
    if str(item.get("Id")) != entry["id"]:
        raise SourceError("Oracle detail identity mismatch")
    title = common.clean(item.get("Title"))
    if title.casefold() != entry["title"].casefold():
        raise SourceError("Oracle detail title mismatch")
    description = item.get("ExternalDescriptionStr") or ""
    text = common.clean(BeautifulSoup(description, "html.parser").get_text(" "))
    if not text:
        raise SourceError("Oracle detail has no external description")
    closes = "Open – see advert"
    end = item.get("ExternalPostedEndDate")
    if end:
        parsed = common.parse_closes_text(
            "/".join(str(end)[:10].split("-")[::-1]))  # ISO -> dd/mm/yyyy
        if parsed is None:
            raise SourceError("malformed Oracle closing date")
        if parsed.date() < common.today():
            return None  # Listed but past its posted end date: not open.
        closes = common.closes_label(parsed)
    else:
        prose = common.tal._CLOSES_PROSE_RE.search(text)
        parsed = common.parse_closes_text(prose.group(1)) if prose else None
        if parsed is not None and parsed.date() >= common.today():
            closes = common.closes_label(parsed)
    place = item.get("PrimaryLocation") or entry["place"]
    return {"title": title, "text": text, "closes": closes,
            "place": common.place_label(place, tenant.place),
            "pay": common.pay_from_text(text)}


def _scan_tenant(tenant, existing_urls, session, sleep):
    source = {"id": tenant.source, "success": False, "jobs": [], "error": ""}
    closed = []
    try:
        client = common.Client(tenant.host, session=session, sleep=sleep)
        client.init_robots()
        _validate_site(client, tenant)
        entries = {}
        for site in tenant.sites:
            for job_id, entry in _list_site(client, tenant, site).items():
                if job_id in entries and entries[job_id]["title"] != entry["title"]:
                    raise SourceError("requisition ID collision across sites")
                entries.setdefault(job_id, entry)
        jobs, details, variant_keys = [], 0, set()
        for entry in entries.values():
            if _INTERNAL_TITLE.search(entry["title"]):
                continue
            if not common.classify(entry["title"]):
                continue
            if details >= MAX_DETAIL_REQUESTS:
                raise SourceError("detail request limit reached; scan incomplete")
            details += 1
            detail = _detail(client, tenant, entry)
            if detail is None:
                continue
            classified = common.classify(detail["title"], detail["text"])
            if not classified:
                continue
            variant = (re.sub(r"[^a-z0-9]+", " ", detail["title"].casefold()).strip(),
                       detail["place"].casefold())
            if variant in variant_keys:
                continue  # CNC-style variant flooding guard.
            variant_keys.add(variant)
            url = ("https://%s/hcmUI/CandidateExperience/en/sites/%s/job/%s"
                   % (tenant.host, entry["site"], entry["id"]))
            jobs.append(common.build_job(
                classified, tenant, detail["title"], detail["place"],
                detail["pay"], detail["closes"], url, entry["id"]))
        for old_url in existing_urls:
            parts = _advert_parts(old_url, tenant)
            if parts is not None and parts[1] not in entries:
                closed.append(old_url)
        source.update(success=True, jobs=jobs, error="")
    except Exception as exc:
        source["error"] = common.clean(str(exc))[:400] or type(exc).__name__
        source["jobs"] = []
        closed = []
    return source, closed


def run(existing_jobs=(), *, tenants=None, session=None, sleep=time.sleep):
    """Scan Oracle tenants; one failing tenant does not fail the others.
    A shared injected session forces sequential scans (tests); otherwise
    tenants run in parallel, each on its own host with its own pacing."""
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

    def scan(key):
        tenant = TENANTS[key]
        return _scan_tenant(tenant, by_host.get(tenant.host, []), session, sleep)

    if session is not None or len(wanted) == 1:
        results = [scan(k) for k in wanted]
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=len(wanted)) as pool:
            results = list(pool.map(scan, wanted))
    closed = []
    for _, tenant_closed in results:
        closed.extend(tenant_closed)
    return {"sources": [s for s, _ in results],
            "closed_urls": list(dict.fromkeys(closed))}
