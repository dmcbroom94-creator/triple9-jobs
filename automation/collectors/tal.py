"""Read-only, narrow Oleeo collector for police tenants. See notes/tal.md.

STAGING (8 Dec 2026): generalised from Avon-only to one tenant at a time.
run(existing_jobs=()) never writes, publishes, schedules, logs in, or submits forms.
The returned partial scan is marked unsuccessful and its jobs discarded on error.
A tenant that fails does not fail the others: each tenant reports its own source.
"""
from collections import namedtuple
from datetime import datetime, timezone
import re
import time
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:  # Permit callers to report failure rather than crash on import.
    requests = None
    BeautifulSoup = None

SOURCE = "avon_oleeo"
HOST = "asp.tal.net"
BOARD = "https://asp.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/"
ROBOTS = "https://asp.tal.net/robots.txt"
USER_AGENT = "Triple9CareersVacancyCollector/1.0"
TIMEOUT = (10, 30)
MIN_DELAY = 10.0
MAX_DELAY = 120.0
MAX_PAGES = 50
MAX_DETAIL_REQUESTS = 100
MAX_BYTES = 2_000_000

_Tenant = namedtuple("_Tenant", ("key", "host", "source", "org", "region", "board", "layout"))
# One entry per Oleeo tenant, verified tenant-by-tenant against the live board.
# "board" is the tenant's external vacancies board; "layout" is "solr" (the
# #results_list table the Avon collector parses) or "links" (vacancies listed
# as plain opportunity links, e.g. Humberside & South Yorkshire).
# Only tenants whose board URL has been verified live are listed here.
TENANTS = {
    "asp": _Tenant("asp", "asp.tal.net", "avon_oleeo", "Avon and Somerset Police", "sw",
                   "https://asp.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "gloucestershireconstabulary": _Tenant("gloucestershireconstabulary", "gloucestershireconstabulary.tal.net", "gloucestershireconstabulary_oleeo", "Gloucestershire Constabulary", "sw",
                   "https://gloucestershireconstabulary.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/6/adv/", "solr"),
    "shrsc": _Tenant("shrsc", "shrsc.tal.net", "shrsc_oleeo", "Shared HR Service Centre", "mid",
                   "https://shrsc.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr"),
    # NOTE 8 Dec 2026: the SHRSC board serves BOTH Derbyshire Constabulary and
    # Leicestershire Police (plus Derbyshire OPCC) -- the board table has an
    # Organisation column per row. The collector currently labels every job
    # from this tenant with the tenant org above, so per-force org is WRONG
    # for this tenant until the org column is parsed (see README §7). Do not
    # deploy this tenant without that fix or Dan accepting the shared label.
    "staffordshirepolice": _Tenant("staffordshirepolice", "staffordshirepolice.tal.net", "staffordshirepolice_oleeo", "Staffordshire Police", "mid",
                   "https://staffordshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr"),
    "westyorkshirepolice": _Tenant("westyorkshirepolice", "westyorkshirepolice.tal.net", "westyorkshirepolice_oleeo", "West Yorkshire Police", "ne",
                   "https://westyorkshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr"),
    "northantspolice": _Tenant("northantspolice", "northantspolice.tal.net", "northantspolice_oleeo", "Northamptonshire Police", "mid",
                   "https://northantspolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "westmerciapolice": _Tenant("westmerciapolice", "westmerciapolice.tal.net", "westmerciapolice_oleeo", "West Mercia Police", "mid",
                   "https://westmerciapolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-5/candidate/jobboard/vacancy/6/adv/", "links"),
    "lincs-police": _Tenant("lincs-police", "lincs-police.tal.net", "lincs-police_oleeo", "Lincolnshire Police", "mid",
                   "https://lincs-police.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "warwickshirepolice": _Tenant("warwickshirepolice", "warwickshirepolice.tal.net", "warwickshirepolice_oleeo", "Warwickshire Police", "mid",
                   "https://warwickshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "links"),
    "hpandsyp": _Tenant("hpandsyp", "hpandsyp.tal.net", "hpandsyp_oleeo", "Humberside & South Yorkshire Police", "ne",
                   "https://hpandsyp.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "links"),
}
AVON = TENANTS["asp"]


class SourceError(Exception):
    pass


def _clean(value):
    return " ".join(str(value or "").split())


def _url(url, base=None, tenant=None):
    """Only HTTPS to the exact employer tenant. Do not follow redirects."""
    tenant = tenant or AVON
    base = base or tenant.board
    host = tenant.host
    if not isinstance(url, str) or not url or any(ord(c) < 32 for c in url):
        raise SourceError("unsafe URL")
    resolved = urljoin(base, url)
    try:
        p = urlsplit(resolved)
        if p.scheme.lower() != "https" or p.hostname != host or p.username or p.password or p.port not in (None, 443):
            raise SourceError("unsafe URL host or scheme")
        path = p.path
        for _ in range(3):
            path = unquote(path)
        if not path.startswith("/vx/") or "\\" in path or any(part in (".", "..") for part in path.split("/")) or any(ord(c) < 32 for c in path):
            raise SourceError("unsafe URL path")
        return urlunsplit(("https", host, p.path, p.query, ""))
    except ValueError as exc:
        raise SourceError("malformed URL") from exc


def _opp_id(url, tenant=None):
    tenant = tenant or AVON
    path = urlsplit(_url(url, tenant=tenant)).path
    match = re.search(r"/candidate/so/(?:[^/]+/)*opp/(\d+)(?:-[^/]*)?/en-GB/?$", path, re.I)
    if not match:
        raise SourceError("not an employer vacancy detail URL")
    return match.group(1)


def _canonical_detail(url, tenant=None):
    tenant = tenant or AVON
    p = urlsplit(_url(url, tenant=tenant))
    _opp_id(url, tenant)
    return urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def _robots_rules(text):
    """Parse matching robots groups, including '*' patterns and longest match."""
    groups = []
    agents, directives = [], []
    for raw in text.splitlines() + ["User-agent: __end__"]:
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = (part.strip() for part in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if directives:
                groups.append((agents, directives))
                agents, directives = [], []
            agents.append(v.lower())
        elif agents and k in ("allow", "disallow", "crawl-delay"):
            directives.append((k, v))
    ua = USER_AGENT.lower().split("/", 1)[0]
    specific = [(a, d) for a, d in groups if any(x != "*" and x and x in ua for x in a)]
    if specific:
        best = max(len(x) for a, _ in specific for x in a if x != "*" and x in ua)
        selected = [d for a, d in specific if any(x != "*" and len(x) == best and x in ua for x in a)]
    else:
        selected = [d for a, d in groups if "*" in a]
    if not groups:
        raise SourceError("unrecognised robots.txt")
    rules, delay = [], MIN_DELAY
    for group in selected:
        for kind, value in group:
            if kind == "crawl-delay":
                try:
                    d = float(value)
                    if not 0 <= d <= MAX_DELAY:
                        raise ValueError()
                    delay = max(delay, d)
                except ValueError as exc:
                    raise SourceError("unsupported robots crawl delay") from exc
            elif value:
                end = value.endswith("$")
                pattern = value[:-1] if end else value
                regex = "^" + re.escape(pattern).replace(r"\*", ".*") + ("$" if end else "")
                rules.append((kind, value, re.compile(regex)))
    return rules, delay


def _allowed(url, rules):
    p = urlsplit(url)
    path = p.path + (("?" + p.query) if p.query else "")
    matched = [(len(v.replace("*", "").rstrip("$")), k == "allow") for k, v, pattern in rules if pattern.search(path)]
    return not matched or max(matched)[1]


class _Client:
    def __init__(self, session, sleep, tenant=None):
        self.session, self.sleep, self.last = session, sleep, None
        self.tenant = tenant or AVON
        self.robots_url = "https://%s/robots.txt" % self.tenant.host
        self.rules, self.delay = [], MIN_DELAY
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html, text/plain;q=0.9"})

    def get(self, url, robots=False):
        if robots:
            if url != self.robots_url:
                raise SourceError("unsafe robots URL")
        else:
            url = _url(url, tenant=self.tenant)
            if not _allowed(url, self.rules):
                raise SourceError("robots.txt disallows requested URL")
        if self.last is not None:
            wait = self.delay - (time.monotonic() - self.last)
            if wait > 0:
                self.sleep(wait)
        self.last = time.monotonic()
        try:
            response = self.session.get(url, timeout=TIMEOUT, allow_redirects=False)
            if response.status_code != 200:
                raise SourceError("HTTP %s for %s" % (response.status_code, urlsplit(url).path))
            if len(response.content) > MAX_BYTES:
                raise SourceError("response too large")
            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and not any(x in content_type for x in ("text/html", "text/plain", "application/xhtml+xml")):
                raise SourceError("unexpected response content type")
            return response.text
        except SourceError:
            raise
        except Exception as exc:
            raise SourceError("network error: %s" % type(exc).__name__) from exc

    def init_robots(self):
        self.rules, self.delay = _robots_rules(self.get(self.robots_url, robots=True))


def _kind(title):
    if re.search(r"\b(?:volunteer|special constable|talent bank|register (?:your )?interest)\b", title, re.I):
        return None
    if re.match(r"^Police Constable\b", title, re.I) or re.fullmatch(r"Detective Sergeant", title, re.I):
        return "police"
    if re.fullmatch(r"Emergency Call Handler\s*/\s*Dispatcher", title, re.I):
        return "control"
    return None


def _next_page(soup, current, tenant=None):
    tenant = tenant or AVON
    links = []
    for a in soup.select('a[rel~="next"], .pagination a, .pager a, [class*="pagination"] a'):
        label = _clean(a.get("aria-label") or a.get_text(" ", strip=True)).lower()
        rel = [str(x).lower() for x in a.get("rel", [])]
        if "next" in rel or re.fullmatch(r"next(?:\s+page)?[\s»›>]*", label):
            if "disabled" not in (a.get("class") or []) and a.get("aria-disabled") != "true":
                if not a.get("href") or a.get("href", "").startswith(("#", "javascript:")):
                    raise SourceError("unsupported next-page control")
                links.append(_url(a["href"], current, tenant=tenant))
    for control in soup.select('.pagination button, .pager button, [class*="pagination"] button, .pagination input, .pager input'):
        label = _clean(control.get("aria-label") or control.get("value") or control.get_text(" ", strip=True)).lower()
        if "next" in label and not control.has_attr("disabled") and control.get("aria-disabled") != "true":
            raise SourceError("unsupported next-page button")
    if len(set(links)) > 1:
        raise SourceError("conflicting next-page links")
    # Numeric pagination without an explicit next cannot be traversed confidently.
    for nav in soup.select('.pagination, .pager, [class*="pagination"]'):
        numbers = [a for a in nav.select('a[href]') if _clean(a.get_text()).isdigit()]
        if numbers and not links:
            active = nav.select_one('.active, [aria-current="page"]')
            if not active or not _clean(active.get_text()).isdigit() or any(int(_clean(a.get_text())) > int(_clean(active.get_text())) for a in numbers):
                raise SourceError("unresolved numeric pagination")
    return links[0] if links else None


def _board(html, url, tenant=None):
    """Parse one board page. Solr layout: the #results_list table (Avon etc).
    Links layout: tenants whose board lists vacancies as plain opportunity
    links (Humberside & South Yorkshire) -- anchors matching the opp pattern,
    outside nav/header/footer, deduplicated by opportunity id. Detail pages
    are still fully validated, so a stray link cannot publish a bad job."""
    tenant = tenant or AVON
    soup = BeautifulSoup(html, "html.parser")
    if tenant.layout == "links":
        entries = []
        seen = {}
        for a in soup.select('a[href]'):
            if a.find_parent(("nav", "header", "footer")):
                continue
            href = a.get("href") or ""
            if "/opp/" not in href:
                continue
            try:
                detail_url = _canonical_detail(urljoin(url, href), tenant)
                oid = _opp_id(detail_url, tenant)
            except SourceError:
                continue
            title = _clean(a.get_text(" ", strip=True))
            if not title:
                continue
            if oid in seen and seen[oid] != title:
                raise SourceError("conflicting duplicate opportunity")
            if oid in seen:
                continue
            seen[oid] = title
            entries.append((oid, title, detail_url))
        if not entries:
            raise SourceError("link-list board unexpectedly empty")
        next_url = _next_page(soup, url, tenant)
        board_path = urlsplit(tenant.board).path
        if next_url and board_path not in urlsplit(next_url).path:
            raise SourceError("unexpected next-page destination")
        return entries, next_url, None
    if not soup.select_one('#results_list table.solr_search_list'):
        raise SourceError("unrecognised vacancy result layout")
    rows = soup.select('#results_list tr.search_res.details_row')
    if not rows:
        text = _clean(soup.select_one('#results_list').get_text(' ', strip=True))
        if not re.search(r'\b(?:no (?:vacancies|results)|0 results)\b', text, re.I):
            raise SourceError("result table unexpectedly empty")
    entries = []
    for row in rows:
        anchors = row.select('a.subject[href]')
        if len(anchors) != 1:
            raise SourceError("malformed vacancy result")
        title = _clean(anchors[0].get_text(' ', strip=True))
        detail_url = _canonical_detail(urljoin(url, anchors[0]['href']), tenant)
        oid = _opp_id(detail_url, tenant)
        row_id = row.get('data-oppid')
        if not title or (row_id and row_id != oid):
            raise SourceError("vacancy identity mismatch")
        entries.append((oid, title, detail_url))
    totals = []
    for node in soup.select('#results_list, .search-results'):
        text = _clean(node.get_text(' ', strip=True))
        for m in re.finditer(r'\b(?:showing\s+)?\d+\s*(?:-|–|to)\s*\d+\s+of\s+(\d+)\b', text, re.I):
            totals.append(int(m.group(1)))
    if totals and len(set(totals)) != 1:
        raise SourceError("inconsistent advertised result counts")
    next_url = _next_page(soup, url, tenant)
    board_path = urlsplit(tenant.board).path
    if next_url and board_path not in urlsplit(next_url).path:
        raise SourceError('unexpected next-page destination')
    end_marker = soup.find(string=re.compile(r'^\s*End of search results\s*$', re.I))
    if not next_url and not totals and not end_marker:
        raise SourceError('missing end-of-results signal')
    return entries, next_url, (totals[0] if totals else None)


def _field_values(soup):
    fields = {}
    for group in soup.select('#vac_desc .form-group'):
        label = group.select_one('.hform_lbl_text')
        value = group.select_one('.form_value .form-control-static') or group.select_one('.form_value')
        if label and value:
            key = _clean(label.get_text(' ', strip=True)).lower()
            if key not in {'location', 'salary', 'closing date', 'rank'}:
                continue
            val = _clean(value.get_text(' ', strip=True))
            if key in fields and fields[key] != val:
                raise SourceError("conflicting detail field: " + key)
            fields[key] = val
    return fields


def _is_closed(soup):
    # Only direct, short, positive closure statements, not generic early-closure warnings.
    # FIX 8 Dec 2026: Oleeo's real closed pages say "This vacancy has now closed
    # to new applicants, ..." and "This vacancy is closed to applications." --
    # neither matched the old patterns, so re-checking a closed legacy advert
    # raised "no explicit open application control" and failed the whole scan.
    # The early-closure warning ("We reserve the right to close this vacancy
    # early ...") starts differently and still does not match.
    pattern = re.compile(r'^(?:sorry[,!]?\s*)?(?:this (?:vacancy|opportunity|job|role) (?:is|has)(?: now)? closed|applications (?:are|have)(?: now)? closed for this (?:vacancy|opportunity|job|role))[.!]?$' , re.I)
    closed_to_applications = re.compile(r'^this vacancy is closed to applications\.?$', re.I)
    closed_to_new = re.compile(r'^this vacancy has now closed to new applicants\b', re.I)
    for s in soup.find_all(string=True):
        text = _clean(s)
        if len(text) >= 180:
            continue
        if pattern.fullmatch(text) or closed_to_applications.fullmatch(text) or closed_to_new.search(text):
            return True
    return False


# Titles that are not vacancies in scope (a volunteer Special Constable
# advert, a familiarisation event, an expression of interest). A legacy feed
# entry with such a title and no Apply control leaves the feed as closed
# rather than failing the whole tenant scan for a stale entry.
# FIX 8 Dec 2026 (Staffordshire): two legacy entries (2896 Special Constable,
# 2977 On-Call Firefighter expression of interest) have no Apply control, so
# re-checking them raised "no explicit open application control" and failed
# the tenant. Ported from the parallel Version B work (tal-extension/).
_EXCLUDED_TITLE = re.compile(
    r"\b(?:volunteer|special\s+constable|talent\s+(?:bank|pool|community)"
    r"|register\s+(?:your\s+)?interest|expressions?\s+of\s+interest"
    r"|webinar|familiarisation\s+event|recruitment\s+(?:day|event)|open\s+day)\b", re.I)


def _detail(html, url, expected_title=None, tenant=None):
    tenant = tenant or AVON
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup.select('script, style, template'):
        tag.decompose()
    if _is_closed(soup):
        return 'closed', None
    main = soup.select_one('#vac_desc')
    heading = main.select_one('h1') if main else None
    if not heading:
        raise SourceError('detail layout or status unrecognised')
    title = _clean(heading.get_text(' ', strip=True))
    if not title or (expected_title and title.casefold() != expected_title.casefold()):
        raise SourceError('detail title mismatch')
    # A currently enabled application form is explicit positive evidence, not merely HTTP 200 or a date.
    forms = soup.select('form.apply-form')
    active = False
    for form in forms:
        action = form.get('action', '')
        try:
            safe_action = _url(action, url, tenant=tenant)
        except SourceError:
            continue
        oid = _opp_id(url, tenant)
        if not re.search(r'/opp/' + re.escape(oid) + r'/apply/en-GB/?$', urlsplit(safe_action).path, re.I):
            continue
        for button in form.select('input[type="submit"], button[type="submit"]'):
            label = _clean(button.get('value') or button.get_text(' ', strip=True))
            if label.lower() == 'apply' and not button.has_attr('disabled') and button.get('aria-disabled') != 'true':
                active = True
    if not active:
        # A legacy feed entry that is not a vacancy in scope (a volunteer
        # Special Constable advert, a familiarisation event, an expression
        # of interest) has no Apply control. It leaves the feed as closed
        # rather than failing the whole tenant for a stale entry.
        if _EXCLUDED_TITLE.search(title):
            return 'closed', None
        raise SourceError('no explicit open application control')
    fields = _field_values(soup)
    if not fields.get('location'):
        raise SourceError('detail location missing')
    date_text = fields.get('closing date', '')
    if date_text:
        try:
            parsed = None
            for fmt in ('%d/%m/%Y, %H:%M', '%d/%m/%Y', '%d %b %Y %H:%M %Z', '%d %b %Y'):
                try:
                    parsed = datetime.strptime(date_text, fmt)
                    break
                except ValueError:
                    pass
            if parsed is None:
                raise ValueError('unrecognised date')
            if parsed.date() < datetime.now(timezone.utc).date():
                raise ValueError('contradictory past date and open control')
            closes = 'Closes ' + parsed.strftime('%-d %b %Y')
        except ValueError as exc:
            raise SourceError('malformed or inconsistent detail closing date') from exc
    else:
        closes = 'Open – see advert'
    return 'open', (title, fields, closes)


def _scan_tenant(tenant, existing, max_detail_requests, session, sleep):
    """Scan one tenant; returns (source_record, closed_urls). A failure here
    marks only this tenant's source failed -- other tenants still report."""
    source = {'id': tenant.source, 'success': False, 'jobs': [], 'error': ''}
    closed = []
    try:
        if not isinstance(max_detail_requests, int) or isinstance(max_detail_requests, bool) or not 1 <= max_detail_requests <= MAX_DETAIL_REQUESTS:
            raise SourceError('invalid detail request limit')
        client = _Client(session or requests.Session(), sleep, tenant)
        client.init_robots()
        url, seen_pages, seen_ids, candidates, totals = tenant.board, set(), {}, [], []
        while url:
            if url in seen_pages or len(seen_pages) >= MAX_PAGES:
                raise SourceError('pagination loop or page limit')
            seen_pages.add(url)
            entries, next_url, total = _board(client.get(url), url, tenant)
            if total is not None:
                totals.append(total)
            for oid, title, detail_url in entries:
                if oid in seen_ids:
                    if seen_ids[oid][0].casefold() != title.casefold():
                        raise SourceError('conflicting duplicate opportunity')
                    continue
                seen_ids[oid] = (title, detail_url)
                if _kind(title):
                    candidates.append((oid, title, detail_url))
            url = next_url
        if totals and (len(set(totals)) != 1 or len(seen_ids) != totals[0]):
            raise SourceError('incomplete or changing result count')
        jobs, details_checked = [], {}
        for oid, title, detail_url in candidates:
            if len(details_checked) >= max_detail_requests:
                raise SourceError('detail request limit reached; scan incomplete')
            # Link-list boards show anchor text that may differ from the
            # detail heading; the detail title is authoritative there.
            title_arg = title if tenant.layout == "solr" else None
            status, data = _detail(client.get(detail_url), detail_url, title_arg, tenant)
            details_checked[oid] = status
            if status != 'open':
                continue
            detail_title, fields, closes = data
            kind = _kind(detail_title)
            if not kind:
                continue
            if kind == 'police':
                expected_rank = 'sergeant' if detail_title.casefold() == 'detective sergeant' else 'constable'
                if not re.fullmatch(r'(?:police\s+)?' + expected_rank, fields.get('rank', ''), re.I):
                    continue  # The title alone may describe a supporting role.
            job = {'cat': kind, 'title': detail_title, 'org': tenant.org, 'place': fields['location'], 'pay': fields.get('salary') or 'See advert', 'closes': closes, 'url': detail_url, 'region': tenant.region, 'source': tenant.source, 'sourceJobId': oid, 'lastCheckedAt': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}
            if kind == 'police':
                job['ptype'] = 'officer'
            jobs.append(job)
        for old_url in existing:
            try:
                old_url = _canonical_detail(old_url, tenant)
                oid = _opp_id(old_url, tenant)
            except (SourceError, TypeError):
                continue  # Other tenants and unsafe links are out of scope.
            if oid in details_checked:
                if details_checked[oid] == 'closed':
                    closed.append(old_url)
                continue
            if len(details_checked) >= max_detail_requests:
                raise SourceError('detail request limit reached; scan incomplete')
            status, _ = _detail(client.get(old_url), old_url, tenant=tenant)
            details_checked[oid] = status
            if status == 'closed':
                closed.append(old_url)
        source.update(success=True, jobs=jobs, error='')
    except Exception as exc:
        source['error'] = _clean(str(exc))[:400] or type(exc).__name__
        source['jobs'] = []
        closed = []
    return source, closed


def run(existing_jobs=(), *, tenants=None, max_detail_requests=MAX_DETAIL_REQUESTS, session=None, sleep=time.sleep):
    """Discover vacancies; optionally check existing source jobs/URL strings for closure.

    tenants: tenant keys to scan (default Avon only, preserving the old
    behaviour). Existing jobs are partitioned by host, so each tenant only
    re-checks its own adverts. max_detail_requests is a safety limit per
    tenant, not an instruction to return success for a partial scan. Callers
    must not use unsuccessful scans to remove or publish jobs.
    """
    wanted = tuple(tenants) if tenants is not None else ("asp",)
    unknown = [t for t in wanted if t not in TENANTS]
    if unknown:
        raise ValueError("unknown tenant: " + ", ".join(unknown))
    result = {'sources': [], 'closed_urls': []}
    if requests is None or BeautifulSoup is None:
        for key in wanted:
            result['sources'].append({'id': TENANTS[key].source, 'success': False, 'jobs': [],
                                      'error': 'missing dependency: requests and beautifulsoup4 required'})
        return result
    if existing_jobs is None:
        existing_jobs = ()
    by_host = {}
    for item in existing_jobs:
        old_url = item.get('url', '') if isinstance(item, dict) else item
        try:
            host = urlsplit(old_url).hostname
        except (ValueError, AttributeError, TypeError):
            continue
        by_host.setdefault(host, []).append(old_url)
    all_closed = []
    for key in wanted:
        tenant = TENANTS[key]
        source, closed = _scan_tenant(tenant, by_host.get(tenant.host, []),
                                      max_detail_requests, session, sleep)
        result['sources'].append(source)
        all_closed.extend(closed)
    result['closed_urls'] = list(dict.fromkeys(all_closed))
    return result
