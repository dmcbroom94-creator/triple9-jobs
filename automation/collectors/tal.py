"""Read-only Oleeo collector for police tenants (widened 11 Dec 2026 to
officer entry routes, all officer ranks, police-staff, control-room, PCSO
and clearly-labelled volunteer vacancies; see _classify). See notes/tal.md.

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

_Tenant = namedtuple("_Tenant", ("key", "host", "source", "org", "region", "board", "layout", "postings"))
# "postings" defaults to () for tenants without seeded TAL postings URLs.
_Tenant.__new__.__defaults__ = ((),)
# One entry per Oleeo tenant, verified tenant-by-tenant against the live board.
# "board" is the tenant's external vacancies board; "layout" is "solr" (the
# #results_list table the Avon collector parses) or "links" (vacancies listed
# as plain opportunity links, e.g. Humberside & South Yorkshire).
# "postings" is a tuple of seeded TAL "postings" advert URLs for that tenant:
# adverts that live outside the board (linked from the employer's own site)
# at /candidate/postings/<id>. Only tenants whose postings URLs have been
# verified live are listed here.
# Only tenants whose board URL has been verified live are listed here.
TENANTS = {
    "asp": _Tenant("asp", "asp.tal.net", "avon_oleeo", "Avon and Somerset Police", "sw",
                   "https://asp.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "gloucestershireconstabulary": _Tenant("gloucestershireconstabulary", "gloucestershireconstabulary.tal.net", "gloucestershireconstabulary_oleeo", "Gloucestershire Constabulary", "sw",
                   "https://gloucestershireconstabulary.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/6/adv/", "solr"),
    "shrsc": _Tenant("shrsc", "shrsc.tal.net", "shrsc_oleeo", "Shared HR Service Centre", "mid",
                   "https://shrsc.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr"),
    # NOTE: the SHRSC board serves BOTH Derbyshire Constabulary and
    # Leicestershire Police (plus Derbyshire OPCC) -- the board table has an
    # Organisation column per row, which _board now parses (11 Dec 2026) so
    # each job carries its real force; the tenant org above is only the
    # fallback when a board has no Organisation column.
    "staffordshirepolice": _Tenant("staffordshirepolice", "staffordshirepolice.tal.net", "staffordshirepolice_oleeo", "Staffordshire Police", "mid",
                   "https://staffordshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr"),
    "westyorkshirepolice": _Tenant("westyorkshirepolice", "westyorkshirepolice.tal.net", "westyorkshirepolice_oleeo", "West Yorkshire Police", "ne",
                   "https://westyorkshirepolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/1/adv/", "solr",
                   # FIX 11 Dec 2026: four transferee vacancies (Q3) are OPEN
                   # but live ONLY as postings links from the force's own
                   # transfer pages -- the external board lists just 15 Police
                   # Staff + 1 Special Constable. All four close 31 Dec 2026.
                   # Verified live 11 Dec 2026. Board staff/special rows are
                   # collected from the board itself since the 11 Dec 2026
                   # widening; do not seed staff postings here.
                   ("https://westyorkshirepolice.tal.net/vx/lang-en-GB/appcentre-3/candidate/postings/3188",
                    "https://westyorkshirepolice.tal.net/vx/lang-en-GB/appcentre-3/candidate/postings/3189",
                    "https://westyorkshirepolice.tal.net/vx/lang-en-GB/appcentre-3/candidate/postings/3190",
                    "https://westyorkshirepolice.tal.net/vx/lang-en-GB/appcentre-3/candidate/postings/3191")),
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
    # Phase 2 (11 Dec 2026, Dan: widen coverage to every force). Each board
    # below was verified live with the collector's plain HTTP client on
    # 11 Dec 2026 and dry-run end to end; layout is as observed, org names
    # match the force pages (automation/seo/force_copy.json) exactly.
    "hampshire-constabulary": _Tenant("hampshire-constabulary", "hampshire-constabulary.tal.net", "hampshire-constabulary_oleeo", "Hampshire & Isle of Wight Constabulary", "se",
                   "https://hampshire-constabulary.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "wiltshireconstabulary": _Tenant("wiltshireconstabulary", "wiltshireconstabulary.tal.net", "wiltshireconstabulary_oleeo", "Wiltshire Police", "sw",
                   "https://wiltshireconstabulary.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "links"),
    "lancashireconstabulary": _Tenant("lancashireconstabulary", "lancashireconstabulary.tal.net", "lancashireconstabulary_oleeo", "Lancashire Constabulary", "nw",
                   "https://lancashireconstabulary.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-4/spa-1/candidate/jobboard/vacancy/1/adv/", "links"),
    "cheshirepolice": _Tenant("cheshirepolice", "cheshirepolice.tal.net", "cheshirepolice_oleeo", "Cheshire Constabulary", "nw",
                   "https://cheshirepolice.tal.net/vx/mobile-0/appcentre-13/brand-3/candidate/jobboard/vacancy/14", "links"),
    "greatermanchesterpolice": _Tenant("greatermanchesterpolice", "greatermanchesterpolice.tal.net", "greatermanchesterpolice_oleeo", "Greater Manchester Police", "nw",
                   "https://greatermanchesterpolice.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-3/candidate/jobboard/vacancy/14/adv/", "solr"),
    "policescotland-spacareers": _Tenant("policescotland-spacareers", "policescotland-spacareers.tal.net", "policescotland-spacareers_oleeo", "Police Scotland", "sco",
                   "https://policescotland-spacareers.tal.net/vx/mobile-0/appcentre-13/brand-3/candidate/jobboard/vacancy/14", "links"),
    # Wales: four forces, one shared host, one tenant per force (per-force
    # appcentre board). Source IDs are per-force; runner.source_scope maps
    # them to the shared host. run() partitions existing jobs by host, so
    # each Welsh tenant re-checks every policejobswales legacy URL for
    # closure -- harmless (same host, detail pages are force-agnostic).
    "southwales": _Tenant("southwales", "policejobswales.tal.net", "southwales_oleeo", "South Wales Police", "wal",
                   "https://policejobswales.tal.net/vx/lang-en-GB/mobile-0/appcentre-SouthWales/brand-3/candidate/jobboard/vacancy/6/adv/", "links"),
    "northwales": _Tenant("northwales", "policejobswales.tal.net", "northwales_oleeo", "North Wales Police", "wal",
                   "https://policejobswales.tal.net/vx/lang-en-GB/mobile-0/appcentre-NorthWales/brand-3/candidate/jobboard/vacancy/9/adv/", "links"),
    "gwent": _Tenant("gwent", "policejobswales.tal.net", "gwent_oleeo", "Gwent Police", "wal",
                   "https://policejobswales.tal.net/vx/appcentre-Gwent/candidate/jobboard/vacancy/7/adv/", "links"),
    "dyfedpowys": _Tenant("dyfedpowys", "policejobswales.tal.net", "dyfedpowys_oleeo", "Dyfed-Powys Police", "wal",
                   "https://policejobswales.tal.net/vx/lang-en-GB/mobile-0/appcentre-DyfedPowys/brand-3/spa-1/candidate/jobboard/vacancy/8/adv/", "links"),
    # Shared Alliance board: Devon & Cornwall + Dorset. Per-job org comes
    # from the advert's Employing Force field (or the prose equivalent);
    # the tenant org is only the fallback when neither names a force, and
    # deliberately names both rather than mislabelling one force's job as
    # the other's. External board verified 200 (no redirect) 11 Dec 2026.
    "dcpanddp-jobs": _Tenant("dcpanddp-jobs", "dcpanddp-jobs.tal.net", "dcpanddp-jobs_oleeo", "Devon & Cornwall Police and Dorset Police", "sw",
                   "https://dcpanddp-jobs.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-4/candidate/jobboard/vacancy/1/adv/", "solr"),
    # Joint Norfolk + Suffolk board: per-job org comes from the location
    # suffix ("(NonUniform Norfolk)" / "(Uniform Suffolk)"); jobs listing
    # both counties keep the shared fallback label.
    "norfolkandsuffolk": _Tenant("norfolkandsuffolk", "norfolkandsuffolk.tal.net", "norfolkandsuffolk_oleeo", "Norfolk Constabulary and Suffolk Constabulary", "east",
                   "https://norfolkandsuffolk.tal.net/vx/lang-en-GB/mobile-0/appcentre-External/brand-6/candidate/jobboard/vacancy/14/adv/", "solr"),
    # NOT YET ADDED (probed 11 Dec 2026, do not add until a dry run verifies):
    # - Thames Valley (thamesvalleypolice.tal.net, External/brand-3/
    #   vacancy/1): Cloudflare 403 "Just a moment..." to the collector's
    #   plain HTTP client on board and detail URLs (robots.txt is 200).
    #   Re-probe; add as links/solr as observed once it fetches.
    # - Bedfordshire/Cambridgeshire/Hertfordshire: tri-force.tal.net
    #   external boards render empty to plain fetch ("no active
    #   vacancies", JS/Solr criteria); bch.tal.net external board variants
    #   302, and its internal board lists internal-only roles that must
    #   not publish. Needs a board that returns external rows plainly,
    #   plus per-force org parsing.
    # - Metropolitan Police (policecareers.tal.net): portal down for
    #   maintenance, board 302s to register-your-interest; maintenance
    #   notice says restored by 21 Dec 2026. Re-verify board, pagination
    #   and the NPCC-vs-Met org rule after 21 Dec 2026.
    # - City of London is not on TAL (Octo FirstClass) -- Phase 4.
}
AVON = TENANTS["asp"]

# Employer pages that link out to TAL postings adverts. Best-effort discovery
# only: the force's site bot-blocks plain HTTP fetches (403 from this sandbox
# on 11 Dec 2026), so discovery usually yields nothing and the seeded
# postings URLs above remain authoritative. A discovery failure must never
# fail a tenant scan -- _discover_postings swallows every failure.
DISCOVERY_PAGES = {
    "westyorkshirepolice": (
        "https://www.westyorkshire.police.uk/jobs-volunteer/transfer-to-us/transferees",
        "https://www.westyorkshire.police.uk/jobs-volunteer/transfer-to-us/detective-transferees",
    ),
}
_DISCOVERY_HOST = "www.westyorkshire.police.uk"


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


# TAL "postings" adverts live outside the board at
# /vx/lang-en-GB/appcentre-3/candidate/postings/<id> (no /opp/ segment, no
# /en-GB suffix). Their numeric IDs share a namespace with opportunity IDs
# on the same host, so the collector keys them as "posting-<id>" everywhere
# (details_checked, sourceJobId) to keep the two apart.
_POSTING_RE = re.compile(r"/candidate/postings/(\d+)(?:[/?#]|$)", re.I)


def _is_posting_url(url, tenant=None):
    try:
        path = urlsplit(_url(url, tenant=tenant)).path
    except (SourceError, TypeError, ValueError):
        return False
    return bool(_POSTING_RE.search(path))


def _posting_id(url, tenant=None):
    path = urlsplit(_url(url, tenant=tenant)).path
    match = _POSTING_RE.search(path)
    if not match:
        raise SourceError("not a TAL postings URL")
    return match.group(1)


def _canonical_posting(url, tenant=None):
    tenant = tenant or AVON
    p = urlsplit(_url(url, tenant=tenant))
    _posting_id(url, tenant)
    return urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def _job_key(url, tenant=None):
    """Stable identity key for a detail URL: bare opportunity ID, or
    "posting-<id>" for a postings advert."""
    if _is_posting_url(url, tenant):
        return "posting-" + _posting_id(url, tenant)
    return _opp_id(url, tenant)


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


# WIDENED 11 Dec 2026 (Dan: "Fix it — widen coverage to every force").
# The old _kind admitted only titles starting "Police Constable", exact
# "Detective Sergeant", exact "Emergency Call Handler / Dispatcher" and
# transferee titles naming a rank, so student-officer/PCEP/PCDA entry
# routes and almost every police-staff vacancy on the scanned boards were
# silently skipped (~136 live board vacancies verifying ~15 jobs).
# _classify now maps a board title to the feed taxonomy:
#   officer  cat=police ptype=officer -- constable/detective ranks (all
#            ranks, abbreviations in label positions), student-officer and
#            entry routes (PCEP/PCDA/DCEP/DHEP/PPD, degree holder, initial
#            entry, new recruit), transferee/rejoiner officer titles.
#   staff    cat=police ptype=staff -- genuine police-staff vacancies on a
#            police board (investigator, analyst, custody/detention,
#            fingerprint/forensic/digital, PCSO, and the rest of the board:
#            every non-junk row on an external police board is a real
#            vacancy, still proven by the detail page's Apply control,
#            location and closing date before it can publish).
#   control  cat=control -- call handler / dispatcher / control-room /
#            contact-centre variants.
#   specials cat=volunteer ptype=officer entry=volunteer; other volunteers
#            cat=volunteer ptype=staff entry=volunteer, admitted only when
#            the title clearly labels the role volunteer/unpaid (a bare
#            "Cadet Leader" is a known volunteer role with no label and
#            stays out).
# Junk stays out: talent banks/pools, register-your-interest and
# expression-of-interest campaign pages, webinars/open days/recruitment
# events, work experience/placements/internships, internal-only adverts.
_OFFICER_RANK = re.compile(r"\b(?:constables?|sergeants?|inspectors?|superintendents?|detectives?|uniformed\s+officers?)\b", re.I)
_TRANSFEREE = re.compile(r"\b(?:transferees?|re[\s\-]?joiners?|transferring)\b", re.I)
_STAFF_SIGNAL = re.compile(r"\b(?:staff|pcso|police\s+community\s+support\s+officer)\b", re.I)
_JUNK_TITLE = re.compile(
    r"\b(?:talent\s+(?:bank|pool|community)|register\s+(?:your\s+)?interest"
    r"|expressions?\s+of\s+interest|webinar|familiarisation\s+event"
    r"|recruitment\s+(?:day|event)|careers?\s+(?:in\s+policing\s+)?event|open\s+day|work\s+experience"
    r"|student\s+placement|internships?|interns?|future\s+(?:vacancies|opportunities)"
    r"|keep\s+me\s+informed|internal\s+(?:only|applicants\s+only))\b", re.I)
_SPECIAL = re.compile(r"\bspecial\s+(?:police\s+)?constables?\b", re.I)
_VOLUNTEER_LABEL = re.compile(r"\b(?:volunteers?|voluntary|unpaid)\b", re.I)
# A paid role managing volunteers is staff, not a volunteer role.
_VOLUNTEER_MANAGER = re.compile(r"\bvolunteers?\s+(?:co-?ordinator|manager|administrator|recruitment)\b"
                                r"|\bco-?ordinator\s+of\s+volunteers?\b", re.I)
# Known volunteer roles whose bare title carries no volunteer label.
_UNLABELLED_VOLUNTEER = re.compile(r"\b(?:assistant\s+|unit\s+)?cadet\s+(?:scheme\s+)?leaders?\b|\bpolice\s+cadets?\b", re.I)
_CONTROL_TITLE = re.compile(
    r"\b(?:call\s+handlers?|call\s+handling|dispatchers?|dispatch\s+operators?|control\s+room"
    r"|contact\s+(?:handlers?|officers?|centre|center|management)"
    r"|communications?\s+(?:centre|center)\b|force\s+contact"
    r"|999\s+contact|occ\b|cad\s+(?:officers?|operators?))\b", re.I)
_PCSO = re.compile(r"\b(?:pcsos?|police\s+community\s+support\s+officers?)\b", re.I)
_ENTRY_ROUTE = re.compile(
    r"\b(?:student\s+officers?|trainee\s+(?:detective|constable)s?"
    r"|pcep|dcep|pcda|dcdhep|dhep|pc[\s\-]?dhep|ppd"
    r"|degree\s+(?:holder\s+)?(?:entry|apprenticeship)|entry\s+(?:programme|program|route)"
    r"|professional\s+policing\s+degree|initial\s+entry"
    r"|new\s+recruits?\b[^)]*\b(?:constables?|officers?|detectives?)\b"
    r"|(?:constables?|officers?|detectives?)\b[^)]*\bnew\s+recruits?\b)", re.I)
_OFFICER_TITLE = re.compile(
    r"\b(?:police\s+(?:constables?|officers?)|detective\s+(?:constables?|sergeants?|inspectors?|chief\s+inspectors?)"
    r"|chief\s+(?:inspectors?|superintendents?)|constables?|sergeants?|inspectors?|superintendents?"
    r"|uniformed\s+officers?|transferring\s+officers?|armed\s+response(?:\s+vehicle)?\s+officers?"
    r"|authorised\s+firearms\s+officers?)\b", re.I)
# Rank abbreviations count only in label positions (start, after a dash or
# slash, parenthesised, "PC - ...", "DC Investigator"), never bare in prose.
_RANK_ABBREV = re.compile(
    r"(?:^|[\-–—/(\[,:]\s*)(?:pc|dc|ps|ds|di|dci)s?\b"
    r"|\b(?:pc|dc|ps|ds|di|dci)s?\s*(?:[\-–—/&]|only\b|pathways?\b|investigator\b)", re.I)
# Rank words as the object of a support role do not make it an officer job.
_OFFICER_OBJECT = re.compile(
    r"\b(?:police|detective)\s+(?:officers?|constables?)\s+(?:training|recruitment|support)\b"
    r"|\b(?:former|ex|retired)[\s\-]+(?:police|detective)\s+(?:officers?|constables?)\b", re.I)
_STAFF_PREFIX = re.compile(r"^\s*(?:[A-Z]{2,}\d*\s*[-–—]\s*)?(?:police\s+)?staff\b", re.I)


def _classify(title, advert_text=None):
    """Map a police-board title to {cat, ptype?, entry?}, or None for junk."""
    title = _clean(title)
    if not title or _JUNK_TITLE.search(title):
        return None
    if re.search(r"\bpolice\s+constable\s+volunteer\b", title, re.I):
        return None  # Ambiguous: not a labelled Special Constable advert.
    if _SPECIAL.search(title):
        return {"cat": "volunteer", "ptype": "officer", "entry": "volunteer"}
    if _VOLUNTEER_LABEL.search(title) and not _VOLUNTEER_MANAGER.search(title):
        return {"cat": "volunteer", "ptype": "staff", "entry": "volunteer"}
    if _UNLABELLED_VOLUNTEER.search(title):
        return None
    if _CONTROL_TITLE.search(title) and not _OFFICER_TITLE.search(title):
        return {"cat": "control"}
    if _PCSO.search(title):
        return {"cat": "police", "ptype": "staff"}
    if _STAFF_PREFIX.search(title):
        return {"cat": "police", "ptype": "staff"}
    entry_route = bool(_ENTRY_ROUTE.search(title))
    officer = entry_route or bool(_OFFICER_TITLE.search(title)) or bool(_RANK_ABBREV.search(title))
    if not officer and _TRANSFEREE.search(title) and not _STAFF_SIGNAL.search(title):
        # Rank-less transferee titles (e.g. "Transferees - Various
        # Non-Armed Roles") are officer roles only when the advert text
        # names an officer rank; otherwise they fall through to staff.
        officer = bool(advert_text and _OFFICER_RANK.search(advert_text))
    if officer and not _OFFICER_OBJECT.search(title):
        job = {"cat": "police", "ptype": "officer"}
        if entry_route:
            job["entry"] = "new"
        return job
    return {"cat": "police", "ptype": "staff"}


def _kind(title, advert_text=None):
    classified = _classify(title, advert_text)
    return classified["cat"] if classified else None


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
            entries.append((oid, title, detail_url, None, None, None))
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
    # Some boards (SHRSC: Derbyshire + Leicestershire + OPCC) carry an
    # Organisation column; parse it so each job names its real force
    # instead of the shared tenant label. Absent column -> tenant org.
    org_index = None
    closes_index = None
    location_index = None
    for header in soup.select('#results_list tr'):
        cells = [_clean(c.get_text(' ', strip=True)).casefold().rstrip('*') for c in header.select('th, td')]
        if org_index is None and ('organisation' in cells or 'organization' in cells):
            org_index = cells.index('organisation') if 'organisation' in cells else cells.index('organization')
        if closes_index is None and 'closing date' in cells:
            closes_index = cells.index('closing date')
        if location_index is None and 'location' in cells:
            location_index = cells.index('location')
        if org_index is not None and closes_index is not None and location_index is not None:
            break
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
        org = None
        board_closes = None
        cells = row.select('td')
        if org_index is not None and org_index < len(cells):
            candidate = _clean(cells[org_index].get_text(' ', strip=True))
            if candidate and len(candidate) <= 120:
                org = candidate
        if closes_index is not None and closes_index < len(cells):
            candidate = _clean(cells[closes_index].get_text(' ', strip=True))
            if candidate and len(candidate) <= 60:
                board_closes = candidate
        board_location = None
        if location_index is not None and location_index < len(cells):
            candidate = _clean(cells[location_index].get_text(' ', strip=True))
            if candidate and len(candidate) <= 200:
                board_location = candidate
        entries.append((oid, title, detail_url, org, board_closes, board_location))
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
            # Labels vary by tenant: "Closing date*" (Northamptonshire).
            key = _clean(label.get_text(' ', strip=True)).lower().rstrip('*:').strip()
            # Label aliases seen live 11 Dec 2026: Norfolk/Suffolk publish
            # "Salary range"; Devon & Cornwall/Dorset name the force in an
            # "Employing Force" field.
            key = {'salary range': 'salary', 'salary band': 'salary', 'employing force': 'org',
                   'force': 'org', 'organisation': 'org',
                   'organization': 'org'}.get(key, key)
            if key not in {'location', 'salary', 'closing date', 'rank', 'org'}:
                continue
            val = _clean(value.get_text(' ', strip=True))
            if key in fields and fields[key] != val:
                if key == 'salary':
                    # Police Scotland publishes both "Salary £34,750" and
                    # "Salary band £34,750 to £39,393"; keep the fuller
                    # £ figure rather than failing the tenant.
                    if '£' in val and ('£' not in fields[key] or len(val) > len(fields[key])):
                        fields[key] = val
                    continue
                if key in ('location', 'org'):
                    # Some adverts list two Location fields (e.g.
                    # Lincolnshire "Headquarters, Nettleham, Other" +
                    # "Hybrid"); publish both rather than failing the
                    # whole tenant scan.
                    if val and val not in fields[key].split(' / '):
                        fields[key] = fields[key] + ' / ' + val
                    continue
                raise SourceError("conflicting detail field: " + key)
            fields[key] = val
    return fields


def _parse_closes_text(text):
    """Parse a closing-date string from a field, board column or prose.
    Returns a datetime or None; never raises."""
    if not text:
        return None
    cleaned = _clean(text).replace(',', ' ')
    cleaned = re.sub(r'\b(?:GMT|BST|UTC)\b', '', cleaned, flags=re.I)
    cleaned = re.sub(r'(\d{1,2})(?:st|nd|rd|th)\b', r'\1', cleaned, flags=re.I)
    cleaned = _clean(cleaned)
    for fmt in ('%d/%m/%Y %H:%M', '%d/%m/%Y', '%d %b %Y %H:%M', '%d %B %Y %H:%M',
                '%d %b %Y', '%d %B %Y', '%d-%b-%Y', '%d-%B-%Y'):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


_CLOSES_PROSE_RE = re.compile(
    r"(?:closing date|applications? close|close[sd]? (?:at|on))\b.{0,80}?"
    r"(\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}"
    r"|\d{1,2}/\d{1,2}/\d{4})", re.I)


def _is_closed(soup):
    # Only direct, short, positive closure statements, not generic early-closure warnings.
    # FIX 8 Dec 2026: Oleeo's real closed pages say "This vacancy has now closed
    # to new applicants, ..." and "This vacancy is closed to applications." --
    # neither matched the old patterns, so re-checking a closed legacy advert
    # raised "no explicit open application control" and failed the whole scan.
    # The early-closure warning ("We reserve the right to close this vacancy
    # early ...") starts differently and still does not match.
    pattern = re.compile(r'^(?:sorry[,!]?\s*)?(?:this (?:vacancy|opportunity|job|role) (?:is|has)(?: now)? closed|applications (?:are|have)(?: now)? closed for this (?:vacancy|opportunity|job|role))[.!]?$' , re.I)
    # FIX 11 Dec 2026: closed TAL *postings* pages say "This opportunity is
    # closed to applications." -- the old pattern only knew "vacancy", so a
    # closed transferee posting (TR08, verified live 11 Dec 2026) was not
    # recognised as closed.
    closed_to_applications = re.compile(r'^this (?:vacancy|opportunity) is closed to applications\.?$', re.I)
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
    r"|webinar|familiarisation\s+event|recruitment\s+(?:day|event)|careers?\s+(?:in\s+policing\s+)?event|open\s+day)\b", re.I)



# Advert org values are short forms ("Devon & Cornwall", "Dorset",
# "Norfolk"); map them to the exact force-page org names so force pages
# and legacy title+org dedupe pick the jobs up. Unknown values that
# already look like a full org name pass through cleaned; anything else
# returns None and the caller falls back to the tenant org.
_ORG_CANONICAL = {
    'devon & cornwall': 'Devon & Cornwall Police',
    'devon and cornwall': 'Devon & Cornwall Police',
    'dorset': 'Dorset Police',
    'norfolk': 'Norfolk Constabulary',
    'suffolk': 'Suffolk Constabulary',
    'bedfordshire': 'Bedfordshire Police',
    'cambridgeshire': 'Cambridgeshire Constabulary',
    'cambridgeshire police': 'Cambridgeshire Constabulary',
    'hertfordshire': 'Hertfordshire Constabulary',
    'hertfordshire police': 'Hertfordshire Constabulary',
    'hampshire': 'Hampshire & Isle of Wight Constabulary',
    'hampshire constabulary': 'Hampshire & Isle of Wight Constabulary',
    'wiltshire constabulary': 'Wiltshire Police',
    'cheshire police': 'Cheshire Constabulary',
    'lancashire police': 'Lancashire Constabulary',
    'dyfed powys police': 'Dyfed-Powys Police',
}


def _canonical_org(value):
    value = _clean(value)
    if not value or len(value) > 120:
        return None
    mapped = _ORG_CANONICAL.get(value.casefold())
    if mapped:
        return mapped
    if re.search(r'\b(?:police|constabulary|opcc|service centre|service center)\b', value, re.I):
        return value
    return None


def _org_from_location(tenant, location, title=''):
    """Norfolk/Suffolk joint board: the location suffix names the force,
    e.g. "Halesworth Police Station (NonUniform Norfolk)"; officer
    campaign adverts carry no location and name the force in the title
    instead ("SUFFOLK PCEP", "Transferee ... (NORFOLK)"). A job naming
    both counties returns None (shared fallback label)."""
    if tenant.key != 'norfolkandsuffolk':
        return None
    for text in (location, title):
        if not text:
            continue
        forces = set()
        for county, org in (('norfolk', 'Norfolk Constabulary'),
                            ('suffolk', 'Suffolk Constabulary')):
            if re.search(r'\b' + county + r'\b', text, re.I):
                forces.add(org)
        if len(forces) == 1:
            return forces.pop()
        if len(forces) > 1:
            return None
    return None


# Some Devon & Cornwall/Dorset adverts carry no structured fields at all;
# the facts are prose: "We are welcoming applications for the role of X
# with Devon & Cornwall Police based at the following location(s):
# Police Headquarters, Exeter Salary: Grade 3 - Starts at £26,613 ..."
_PROSE_FACTS_RE = re.compile(
    r"\bwith ([A-Z][A-Za-z& ]+?(?:Police|Constabulary)) based at the following "
    r"location\(s\): (.+?)(?: Salary:| Type of employment:|$)")
_PROSE_LOCATION_RE = re.compile(r"\blocation\(s\): (.+?)(?: Salary:| Type of employment:|$)", re.I)
_PROSE_SALARY_RE = re.compile(r"\bSalary: ((?:Grade|Scale) [^£]*£[\d,]+[^.]*)", re.I)

def _detail(html, url, expected_title=None, tenant=None, board_closes=None, board_location=None):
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
            if label.lower() in ('apply', 'apply now') and not button.has_attr('disabled') and button.get('aria-disabled') != 'true':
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
    # Advert prose lets _classify prove rank-less transferee titles are
    # officer roles; it is never published.
    advert_text = _clean(main.get_text(' ', strip=True))
    if not fields.get('location') or not fields.get('org'):
        prose = _PROSE_FACTS_RE.search(advert_text)
        if prose:
            fields.setdefault('org', prose.group(1))
            fields.setdefault('location', prose.group(2).strip(' .'))
        elif not fields.get('location'):
            loc = _PROSE_LOCATION_RE.search(advert_text)
            if loc:
                fields['location'] = loc.group(1).strip(' .')
    if not fields.get('salary'):
        sal = _PROSE_SALARY_RE.search(advert_text)
        if sal:
            fields['salary'] = _clean(sal.group(1)).split(' Please note')[0].strip()
    if not fields.get('org'):
        employer = re.search(r'\bEmployer: (.+?)(?: Salary:| Hours:| Location:|$)', advert_text)
        if employer:
            fields['org'] = employer.group(1).strip(' .')
    if not fields.get('location') and board_location:
        # Officer campaign adverts (Norfolk/Suffolk transferee/PCEP) often
        # carry no Location field; the board row location is authoritative
        # enough and also names the force on the joint board.
        fields['location'] = board_location
    if not fields.get('location'):
        # Forcewide officer campaigns (Police Scotland Police Officer /
        # Rejoiner / Special Constable) publish no location anywhere.
        # The detail layout and open Apply control are already proven, so
        # publish as Forcewide rather than failing the whole tenant.
        fields['location'] = 'Forcewide'
    date_text = fields.get('closing date', '')
    if date_text:
        parsed = _parse_closes_text(date_text)
        if parsed is None or parsed.date() < datetime.now(timezone.utc).date():
            raise SourceError('malformed or inconsistent detail closing date')
        closes = 'Closes ' + parsed.strftime('%-d %b %Y')
    else:
        # Several tenants publish no Closing date field; the real date is
        # on the board row or in the advert prose. Use it when it parses
        # and is not past (the open Apply control outranks a stale date);
        # never invent one.
        closes = 'Open – see advert'
        prose = _CLOSES_PROSE_RE.search(advert_text)
        for candidate in (board_closes, prose.group(1) if prose else None):
            parsed = _parse_closes_text(candidate)
            if parsed is not None and parsed.date() >= datetime.now(timezone.utc).date():
                closes = 'Closes ' + parsed.strftime('%-d %b %Y')
                break
    return 'open', (title, fields, closes, advert_text)


# Closing dates on postings pages live in the advert prose, e.g. "Closing
# date: 31st December 2026 at 23:55 hours." -- there is no structured
# Closing date field and no salary on the page.
_POSTING_CLOSE_RE = re.compile(
    r"Closing date:\s*(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})"
    r"(?:\s+at\s+(\d{1,2}):(\d{2}))?", re.I)


def _posting_detail(html, url, tenant=None):
    """Parse a TAL postings advert (/candidate/postings/<id>). Same contract
    as _detail -- ('open', (title, location, closes, advert_text)) or
    ('closed', None) -- but for the postings layout: the heading is a plain
    <h1> (no #vac_desc), Location is a .form-group field, the closing date
    is prose inside the Job Advert field, there is no salary and no Rank
    field, and the Apply control is a plain form whose action ends
    /candidate/postings/<id>/apply. The rank check is the caller's _kind
    admission (with advert text), not a Rank field: transferee adverts are
    multi-rank by nature."""
    tenant = tenant or AVON
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup.select('script, style, template'):
        tag.decompose()
    if _is_closed(soup):
        return 'closed', None
    heading = soup.find('h1')
    if not heading:
        raise SourceError('posting layout or status unrecognised')
    title = _clean(heading.get_text(' ', strip=True))
    if not title:
        raise SourceError('posting title missing')
    pid = _posting_id(url, tenant)
    active = False
    for form in soup.select('form'):
        action = form.get('action', '')
        try:
            safe_action = _url(action, url, tenant=tenant)
        except SourceError:
            continue
        if not re.search(r'/candidate/postings/' + re.escape(pid) + r'/apply/?$', urlsplit(safe_action).path, re.I):
            continue
        for button in form.select('input[type="submit"], button[type="submit"], button'):
            label = _clean(button.get('value') or button.get_text(' ', strip=True))
            if label.lower() in ('apply', 'apply now') and not button.has_attr('disabled') and button.get('aria-disabled') != 'true':
                active = True
    if not active:
        if _EXCLUDED_TITLE.search(title):
            return 'closed', None
        raise SourceError('no explicit open application control')
    location = None
    advert_text = ''
    for group in soup.select('.form-group'):
        label = group.select_one('.hform_lbl_text')
        value = group.select_one('.form_value .form-control-static') or group.select_one('.form_value')
        if not label or not value:
            continue
        key = _clean(label.get_text(' ', strip=True)).lower()
        val = _clean(value.get_text(' ', strip=True))
        if key == 'location' and val:
            location = val
        elif key == 'job advert':
            advert_text = val
    if not location:
        raise SourceError('posting location missing')
    closes = 'Open – see advert'
    match = _POSTING_CLOSE_RE.search(advert_text)
    if match:
        parsed = None
        day, month, year = match.group(1), match.group(2), match.group(3)
        hour, minute = match.group(4) or '0', match.group(5) or '0'
        for fmt in ('%d %B %Y %H:%M', '%d %b %Y %H:%M'):
            try:
                parsed = datetime.strptime('%s %s %s %s:%s' % (day, month, year, hour, minute), fmt)
                break
            except ValueError:
                pass
        if parsed is None:
            raise SourceError('malformed posting closing date')
        if parsed.date() < datetime.now(timezone.utc).date():
            raise SourceError('contradictory past date and open control')
        closes = 'Closes ' + parsed.strftime('%-d %b %Y')
    return 'open', (title, location, closes, advert_text)


def _discover_postings(tenant, session):
    """Best-effort discovery of TAL postings links from the employer's own
    transfer pages (DISCOVERY_PAGES). Returns canonical postings URLs.
    Never raises and never fails a scan: any failure -- the force's site
    bot-blocks plain fetches, a page moves, a link is malformed -- yields
    no links for that page. The seeded postings URLs remain authoritative."""
    found = []
    try:
        pages = DISCOVERY_PAGES.get(tenant.key, ())
        if not pages or session is None:
            return []
        for page_url in pages:
            try:
                response = session.get(page_url, timeout=(10, 30), allow_redirects=False)
            except Exception:
                continue
            if getattr(response, "status_code", None) != 200:
                continue
            content = getattr(response, "text", "") or ""
            if not isinstance(content, str) or len(content) > MAX_BYTES:
                continue
            soup = BeautifulSoup(content, "html.parser")
            for a in soup.select('a[href]'):
                href = a.get("href") or ""
                if "/candidate/postings/" not in href:
                    continue
                try:
                    canon = _canonical_posting(urljoin(page_url, href), tenant)
                except SourceError:
                    continue
                if canon not in found:
                    found.append(canon)
    except Exception:
        return []
    return found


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
            for oid, title, detail_url, org, board_closes, board_location in entries:
                if oid in seen_ids:
                    if seen_ids[oid][0].casefold() != title.casefold():
                        raise SourceError('conflicting duplicate opportunity')
                    continue
                seen_ids[oid] = (title, detail_url)
                if _kind(title):
                    candidates.append((oid, title, detail_url, org, board_closes, board_location))
            url = next_url
        if totals and (len(set(totals)) != 1 or len(seen_ids) != totals[0]):
            raise SourceError('incomplete or changing result count')
        jobs, details_checked = [], {}
        for oid, title, detail_url, org, board_closes, board_location in candidates:
            if len(details_checked) >= max_detail_requests:
                raise SourceError('detail request limit reached; scan incomplete')
            # Link-list boards show anchor text that may differ from the
            # detail heading; the detail title is authoritative there.
            title_arg = title if tenant.layout == "solr" else None
            status, data = _detail(client.get(detail_url), detail_url, title_arg, tenant, board_closes, board_location)
            details_checked[oid] = status
            if status != 'open':
                continue
            detail_title, fields, closes, advert_text = data
            classified = _classify(detail_title, advert_text)
            if not classified:
                continue
            # Rank-field contradiction check: an officer title whose Rank
            # field says Staff/PCSO is a supporting role, not an officer
            # vacancy. A missing or officer Rank field never vetoes --
            # student-officer and staff adverts often carry no Rank, or a
            # rank wording outside the old constable/sergeant pair.
            if classified.get('ptype') == 'officer' and classified.get('entry') != 'volunteer':
                if re.search(r'\b(?:staff|pcso|police\s+community\s+support)\b', fields.get('rank', ''), re.I):
                    continue
            # Salary fields sometimes carry junk ("N/A - N/A", pro-rata
            # fragments on volunteer adverts); publish pay only when the
            # advert states a £ figure, never invent one.
            salary = fields.get('salary') or ''
            pay = salary if '£' in salary else 'See advert'
            job_org = (_canonical_org(fields.get('org')) or _canonical_org(org)
                       or _org_from_location(tenant, fields['location'], detail_title) or tenant.org)
            job = {'cat': classified['cat'], 'title': detail_title, 'org': job_org, 'place': fields['location'], 'pay': pay, 'closes': closes, 'url': detail_url, 'region': tenant.region, 'source': tenant.source, 'sourceJobId': oid, 'lastCheckedAt': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}
            if 'ptype' in classified:
                job['ptype'] = classified['ptype']
            if 'entry' in classified:
                job['entry'] = classified['entry']
            jobs.append(job)
        # TAL postings adverts (seeded URLs + best-effort discovery): they
        # live outside the board, so they are fetched as extra candidates.
        # The rank-field check does not apply -- postings pages carry no
        # Rank field and transferee adverts are multi-rank by nature; the
        # _kind admission (title + advert text) is the gate. No salary is
        # published on a postings page, so pay is always 'See advert'.
        posting_urls = []
        for raw in list(tenant.postings or []):
            canon = _canonical_posting(raw, tenant)
            if canon not in posting_urls:
                posting_urls.append(canon)
        for found in _discover_postings(tenant, client.session):
            if found not in posting_urls:
                posting_urls.append(found)
        for posting_url in posting_urls:
            key = _job_key(posting_url, tenant)
            if key in details_checked:
                continue
            if len(details_checked) >= max_detail_requests:
                raise SourceError('detail request limit reached; scan incomplete')
            status, data = _posting_detail(client.get(posting_url), posting_url, tenant)
            details_checked[key] = status
            if status != 'open':
                continue
            detail_title, location, closes, advert_text = data
            classified = _classify(detail_title, advert_text)
            if not classified:
                continue
            job = {'cat': classified['cat'], 'title': detail_title, 'org': tenant.org, 'place': location, 'pay': 'See advert', 'closes': closes, 'url': posting_url, 'region': tenant.region, 'source': tenant.source, 'sourceJobId': key, 'lastCheckedAt': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}
            if 'ptype' in classified:
                job['ptype'] = classified['ptype']
            if 'entry' in classified:
                job['entry'] = classified['entry']
            jobs.append(job)
        for old_url in existing:
            try:
                if _is_posting_url(old_url, tenant):
                    old_url = _canonical_posting(old_url, tenant)
                    key = _job_key(old_url, tenant)
                    posting = True
                else:
                    old_url = _canonical_detail(old_url, tenant)
                    key = _opp_id(old_url, tenant)
                    posting = False
            except (SourceError, TypeError):
                continue  # Other tenants and unsafe links are out of scope.
            if key in details_checked:
                if details_checked[key] == 'closed':
                    closed.append(old_url)
                continue
            if len(details_checked) >= max_detail_requests:
                raise SourceError('detail request limit reached; scan incomplete')
            if posting:
                status, _ = _posting_detail(client.get(old_url), old_url, tenant)
            else:
                status, _ = _detail(client.get(old_url), old_url, tenant=tenant)
            details_checked[key] = status
            if status == 'closed':
                closed.append(old_url)
        source.update(success=True, jobs=jobs, error='')
    except Exception as exc:
        source['error'] = _clean(str(exc))[:400] or type(exc).__name__
        source['jobs'] = []
        closed = []
    return source, closed


MAX_WORKERS = 8


def run(existing_jobs=(), *, tenants=None, max_detail_requests=MAX_DETAIL_REQUESTS, session=None, sleep=time.sleep, session_factory=None, max_workers=MAX_WORKERS):
    """Discover vacancies; optionally check existing source jobs/URL strings for closure.

    tenants: tenant keys to scan (default Avon only, preserving the old
    behaviour). Existing jobs are partitioned by host, so each tenant only
    re-checks its own adverts. max_detail_requests is a safety limit per
    tenant, not an instruction to return success for a partial scan. Callers
    must not use unsuccessful scans to remove or publish jobs.

    Parallelism (Phase 3, 11 Dec 2026): sequential scanning of 22 tenants
    at the 10s per-host pacing is ~470 requests / ~78 minutes, close to
    the daily workflow timeout. Tenants are therefore grouped by host and
    host groups run concurrently (capped at max_workers): pacing is per
    host and unchanged, tenants sharing a host (the four Welsh forces)
    still scan sequentially, and results keep tenant order. Each tenant
    gets its own session. A shared injected session (tests) or
    max_workers=1 forces the old sequential path.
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
    def scan(key, tenant_session):
        tenant = TENANTS[key]
        return _scan_tenant(tenant, by_host.get(tenant.host, []),
                            max_detail_requests, tenant_session, sleep)
    if session is not None or max_workers == 1 or len(wanted) == 1:
        results = [scan(key, session) for key in wanted]
    else:
        factory = session_factory or requests.Session
        groups = {}
        for key in wanted:
            groups.setdefault(TENANTS[key].host, []).append(key)
        def scan_group(keys):
            return {key: scan(key, factory()) for key in keys}
        from concurrent.futures import ThreadPoolExecutor
        workers = max(1, min(max_workers, len(groups)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            grouped = list(pool.map(scan_group, groups.values()))
        by_key = {}
        for group in grouped:
            by_key.update(group)
        results = [by_key[key] for key in wanted]
    all_closed = []
    for source, closed in results:
        result['sources'].append(source)
        all_closed.extend(closed)
    result['closed_urls'] = list(dict.fromkeys(all_closed))
    return result
