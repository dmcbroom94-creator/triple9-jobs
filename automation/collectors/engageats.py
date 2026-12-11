"""Read-only EngageATS collector: Cleveland Police + North Yorkshire Police
(Phase 3, 11 Dec 2026). See notes in _police_common for the shared contract.

Verified live 11 Dec 2026 (plain HTTP, collector user-agent):
- Both tenants serve the listing at /V2/Vacancy (North Yorkshire confirmed,
  not assumed: 12 openings, Page 1 of 2; Cleveland 10, Page 1 of 1).
- Listing rows carry title, department/category, closing date (+time or
  "Ongoing"), an enabled "Apply now" button (btn-apply-now-<id>) and a
  "View job" button whose data-param1 is the advert URL
  /Vacancies/W/<n>/0/<vacancyId>/<tenantCode>/<slug>. The vacancyId segment
  is the stable sourceJobId; tenant codes are 19486 (Cleveland) and 21992
  (North Yorkshire) and are validated on every advert.
- Pagination is the site's own read-only search POST
  (/V2/Vacancy/ApplySearchFilter, searchControlViewModel[PageNo]=n) returning
  JSON {searchControl, searchResults}; it needs the session cookie from the
  listing GET. This is a search, never an application submit.
- Detail pages carry the heading, Posted/Closing date+time, an Apply now
  button (apply-application-btn, data-vacancyapplyurl) and a Save button
  naming data-vacancyid/data-locationid, which must match the advert URL.
  Place/pay live in the meta-description label block ("Locations : Forcewide
  Contract Type : ... Salary Range : ...") and advert prose.
- Stale adverts stay reachable after closing, so closure is judged from
  listing absence + closing date, never from the detail page alone: an
  existing feed URL absent from a complete listing scan is closed.
- robots.txt (both hosts): only /*.axd disallowed.
"""
from collections import namedtuple
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit


def _load_common():
    spec = importlib.util.spec_from_file_location(
        "triple9_police_common_engageats",
        Path(__file__).resolve().parent / "_police_common.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


common = _load_common()
SourceError = common.SourceError
BeautifulSoup = common.BeautifulSoup
requests = common.requests

_EngageTenant = namedtuple("_EngageTenant",
                           ("key", "host", "source", "org", "region", "code", "place"))
TENANTS = {
    "cleveland": _EngageTenant(
        "cleveland", "clevelandpolice.engageats.co.uk", "cleveland_engageats",
        "Cleveland Police", "ne", "19486", "Cleveland"),
    "northyorkshire": _EngageTenant(
        "northyorkshire", "northyorkshirepolice.engageats.co.uk",
        "northyorkshire_engageats", "North Yorkshire Police", "ne", "21992",
        "North Yorkshire"),
}
MAX_PAGES = 20
MAX_DETAIL_REQUESTS = 100
_ADVERT_RE = re.compile(r"^/Vacancies/W/\d+/0/(\d+)/(\d+)/[A-Za-z0-9][A-Za-z0-9\-]*$")


def _advert_id(url, tenant):
    try:
        p = urlsplit(url)
    except (ValueError, AttributeError):
        return None
    if p.scheme.lower() != "https" or p.hostname != tenant.host or p.query:
        return None
    match = _ADVERT_RE.match(p.path)
    if not match or match.group(2) != tenant.code:
        return None
    return match.group(1)


def _listing(html, tenant):
    """Parse one listing page -> (entries, total, page, pages).
    entries: dicts with id/title/url/closes_text/apply."""
    soup = BeautifulSoup(html, "html.parser")
    text = common.clean(soup.get_text(" "))
    total_match = re.search(r"\b(\d+)\s+Job openings\b", text)
    page_match = re.search(r"\bPage\s+(\d+)\s+of\s+(\d+)\b", text)
    if not total_match or not page_match:
        raise SourceError("unrecognised EngageATS listing layout")
    total, page, pages = (int(total_match.group(1)), int(page_match.group(1)),
                          int(page_match.group(2)))
    entries = []
    for view in soup.select("button.btn-search-results-view"):
        url = view.get("data-param1") or ""
        vacancy_id = _advert_id(url, tenant)
        if vacancy_id is None:
            raise SourceError("listing advert URL does not match tenant pattern")
        panel = view
        for _ in range(6):
            panel = panel.parent
            if panel is None:
                break
            if panel.select_one(".ats-heading-font"):
                break
        heading = panel.select_one(".ats-heading-font") if panel is not None else None
        title = common.clean(heading.get_text(" ")) if heading else ""
        if not title:
            raise SourceError("listing row without a title")
        panel_text = common.clean(panel.get_text(" "))
        closes_match = re.search(r"Closing Date:\s*(\d{2}/\d{2}/\d{4}|Ongoing)", panel_text, re.I)
        apply_btn = panel.select_one("button.btn-search-results-apply")
        apply_id = None
        if apply_btn is not None:
            m = re.search(r"VacancyId=(\d+)", apply_btn.get("data-param1") or "")
            apply_id = m.group(1) if m else None
        entries.append({"id": vacancy_id, "title": title, "url": url,
                        "closes_text": closes_match.group(1) if closes_match else None,
                        "apply_id": apply_id})
    if total == 0 and entries:
        raise SourceError("listing total contradicts rows")
    return entries, total, page, pages


_META_LABELS = ("Vacancy Type", "Role Category", "Area Command / Departments",
                "Department", "Team", "Locations", "Location", "Contract Type",
                "Contract", "Hours", "Salary Range", "Salary")


def _meta_fields(soup):
    """The detail meta description is a label block:
    'Locations : Forcewide   Contract Type : Permanent   Salary Range : ...'"""
    fields = {}
    for meta in soup.select("meta[name=description], meta[property='og:description']"):
        content = common.clean(meta.get("content") or "")
        if " : " not in content:
            continue
        pattern = r"(%s)\s*:\s*(.*?)(?=\s+(?:%s)\s*:|$)" % (
            "|".join(re.escape(x) for x in _META_LABELS),
            "|".join(re.escape(x) for x in _META_LABELS))
        for label, value in re.findall(pattern, content):
            value = value.strip(" ,")
            if value and label not in fields:
                fields[label] = value
        if fields:
            break
    return fields


def _detail(html, tenant, expected_id, expected_title):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("script, style, template"):
        tag.decompose()
    heading = soup.select_one(".ats-heading-font")
    title = common.clean(heading.get_text(" ")) if heading else ""
    if not title or title.casefold() != expected_title.casefold():
        raise SourceError("detail title mismatch")
    save = soup.select_one("#btn-save-vacancy")
    if (save is None or save.get("data-vacancyid") != expected_id
            or save.get("data-locationid") != tenant.code):
        raise SourceError("detail identity mismatch")
    apply_btn = soup.select_one("button.apply-application-btn")
    if (apply_btn is None or common.clean(apply_btn.get_text(" ")).lower() != "apply now"
            or apply_btn.has_attr("disabled")):
        raise SourceError("no explicit open application control")
    text = common.clean(soup.get_text(" "))
    closes_match = re.search(r"Closing date:\s*(\d{2}/\d{2}/\d{4}|Ongoing)", text, re.I)
    fields = _meta_fields(soup)
    place = fields.get("Locations") or fields.get("Location")
    if not place:
        m = re.search(r"\bLocation\s*[:\-]\s*([^.]{3,80})", text)
        place = m.group(1) if m else None
    salary = fields.get("Salary Range") or fields.get("Salary") or ""
    pay = common.pay_from_text("Salary: " + salary) if "£" in salary else common.pay_from_text(text)
    return {"title": title, "text": text,
            "closes_text": closes_match.group(1) if closes_match else None,
            "place": common.place_label(place, tenant.place), "pay": pay}


def _closes_label(listing_text, detail_text):
    """Listing and detail must agree; 'Ongoing' is honestly open-ended.
    A past closing date on a listed advert means it is not open."""
    values = {v for v in (listing_text, detail_text) if v}
    if len(values) > 1:
        raise SourceError("listing/detail closing dates disagree")
    value = values.pop() if values else None
    if value is None or value.casefold() == "ongoing":
        return "Open – see advert"
    parsed = common.parse_closes_text(value)
    if parsed is None:
        raise SourceError("malformed closing date")
    if parsed.date() < common.today():
        return None  # Listed but past its closing date: not open.
    return common.closes_label(parsed)


def _scan_tenant(tenant, existing_urls, session, sleep):
    source = {"id": tenant.source, "success": False, "jobs": [], "error": ""}
    closed = []
    try:
        client = common.Client(tenant.host, session=session, sleep=sleep)
        client.init_robots()
        listing_url = "https://%s/V2/Vacancy" % tenant.host
        entries, total, page, pages = _listing(client.get(listing_url).text, tenant)
        if page != 1 or pages > MAX_PAGES:
            raise SourceError("unexpected listing pagination")
        seen = {}
        for entry in entries:
            seen[entry["id"]] = entry
        for next_page in range(2, pages + 1):
            response = client.post(
                "https://%s/V2/Vacancy/ApplySearchFilter" % tenant.host,
                data={"searchControlViewModel[Criteria]": "",
                      "searchControlViewModel[PostCode]": "",
                      "searchControlViewModel[TravelDistance]": "0",
                      "searchControlViewModel[SortBy]": "",
                      "searchControlViewModel[Type]": "",
                      "searchControlViewModel[PageNo]": str(next_page)})
            try:
                payload = json.loads(response.text)
                page_html = payload["searchResults"]
            except (ValueError, KeyError, TypeError) as exc:
                raise SourceError("unrecognised pagination response") from exc
            page_entries, page_total, page_no, page_pages = _listing(page_html, tenant)
            if page_total != total or page_no != next_page or page_pages != pages:
                raise SourceError("inconsistent listing pagination")
            for entry in page_entries:
                if entry["id"] in seen and seen[entry["id"]]["title"] != entry["title"]:
                    raise SourceError("conflicting duplicate vacancy")
                seen[entry["id"]] = entry
        if len(seen) != total:
            raise SourceError("incomplete listing: %d of %d" % (len(seen), total))
        jobs = []
        details = 0
        for entry in seen.values():
            if common.INTERNAL_TITLE.search(entry["title"]):
                continue
            if not common.classify(entry["title"]):
                continue
            if entry["apply_id"] != entry["id"]:
                # No enabled Apply control for this exact advert on the
                # listing: not positive evidence it is open.
                continue
            if details >= MAX_DETAIL_REQUESTS:
                raise SourceError("detail request limit reached; scan incomplete")
            details += 1
            detail = _detail(client.get(entry["url"]).text, tenant,
                             entry["id"], entry["title"])
            classified = common.classify(detail["title"], detail["text"])
            if not classified:
                continue
            closes = _closes_label(entry["closes_text"], detail["closes_text"])
            if closes is None:
                continue
            jobs.append(common.build_job(
                classified, tenant, detail["title"], detail["place"],
                detail["pay"], closes, entry["url"], entry["id"]))
        # Closure = absence from this complete listing (stale detail pages
        # stay reachable, so they prove nothing either way).
        for old_url in existing_urls:
            old_id = _advert_id(old_url, tenant)
            if old_id is not None and old_id not in seen:
                closed.append(old_url)
        source.update(success=True, jobs=jobs, error="")
    except Exception as exc:
        source["error"] = common.clean(str(exc))[:400] or type(exc).__name__
        source["jobs"] = []
        closed = []
    return source, closed


def run(existing_jobs=(), *, tenants=None, session=None, sleep=time.sleep):
    """Scan EngageATS tenants; one failing tenant does not fail the other.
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
