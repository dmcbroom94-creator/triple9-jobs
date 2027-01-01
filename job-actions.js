/* Triple 9 Careers — job page actions: Save job / Share / Email me jobs like this.
   No external dependencies. Injected on /jobs/*.html pages (and the job-page
   template) via <script src="/job-actions.js" defer></script>. */
(function () {
  'use strict';

  var STORAGE_KEY = 't9-saved-jobs';

  /* ---- Alert-parameter mapping (pure; also exported for Node tests) ---- */

  function detectService(title, org) {
    var o = (org || '').toLowerCase();
    var t = (title || '').toLowerCase();
    // The hiring organisation is the strongest signal (e.g. a paramedic
    // role inside a police force is still a police job).
    if (/\bfire\b|firefighter/.test(o)) return 'fire';
    if (/ambulance/.test(o)) return 'ambulance';
    if (/prison|\bhmp\b|ministry of justice/.test(o)) return 'prison';
    if (/police|constabulary/.test(o)) return 'police';
    // Fall back to the job title.
    if (/firefighter|\bfire\b/.test(t)) return 'fire';
    if (/paramedic|ambulance/.test(t)) return 'ambulance';
    if (/prison/.test(t)) return 'prison';
    if (/police|constable|sergeant|inspector|detective/.test(t)) return 'police';
    return null;
  }

  function detectRank(title, service) {
    var t = (title || '').toLowerCase();
    // Most specific / senior first, so "Detective Sergeant" maps to
    // sergeant and "Detective Constable" maps to detective.
    if (/inspector/.test(t)) return 'inspector';
    if (/sergeant/.test(t)) return 'sergeant';
    if (/prison officer/.test(t)) return 'prison-officer';
    if (/firefighter/.test(t)) return 'firefighter';
    if (/paramedic/.test(t)) return 'paramedic';
    if (/detective/.test(t)) return 'detective';
    if (/constable/.test(t)) return 'constable';
    if (/police staff|civilian/.test(t)) return 'police-staff';
    // A police role with no officer rank is a police-staff role
    // (volunteer roles excepted — they are neither officers nor staff).
    if (service === 'police' && !/volunteer/.test(t)) return 'police-staff';
    return null;
  }

  function deriveAlertParams(title, org) {
    var category = detectService(title, org);
    var params = {};
    if (category) params.category = category;
    var rank = detectRank(title, category);
    if (rank) params.rank = rank;
    if (/transferee/.test((title || '').toLowerCase())) params.route = 'transferee';
    return params;
  }

  function buildAlertsUrl(title, org) {
    var params = deriveAlertParams(title, org);
    var qs = Object.keys(params)
      .map(function (k) { return k + '=' + encodeURIComponent(params[k]); })
      .join('&');
    return '/job-alerts/' + (qs ? '?' + qs : '');
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      deriveAlertParams: deriveAlertParams,
      buildAlertsUrl: buildAlertsUrl
    };
  }

  /* ---- Browser behaviour ---- */

  if (typeof document === 'undefined' || typeof window === 'undefined') return;

  // Only on individual job pages: /jobs/<slug>.html (live canonicals may
  // be served as /jobs/<slug>/, so accept that form too).
  if (!/^\/jobs\/[^/]+(\.html)?\/?$/.test(window.location.pathname)) return;
  if (document.querySelector('.t9-job-actions')) return;

  function jobPosting() {
    var scripts = document.querySelectorAll('script[type="application/ld+json"]');
    for (var i = 0; i < scripts.length; i++) {
      try {
        var data = JSON.parse(scripts[i].textContent);
        var items = Array.isArray(data) ? data : (data['@graph'] || [data]);
        for (var j = 0; j < items.length; j++) {
          if (items[j] && items[j]['@type'] === 'JobPosting') return items[j];
        }
      } catch (e) { /* ignore malformed JSON-LD and keep looking */ }
    }
    return null;
  }

  var posting = jobPosting() || {};
  var org = '';
  if (posting.hiringOrganization) {
    org = typeof posting.hiringOrganization === 'string'
      ? posting.hiringOrganization
      : (posting.hiringOrganization.name || '');
  }
  var h1 = document.querySelector('h1');
  var title = posting.title || (h1 && h1.textContent.trim()) || document.title;
  var canonical = document.querySelector('link[rel="canonical"]');
  var url = (canonical && canonical.href) || window.location.href.split('#')[0];

  function readSaved() {
    try {
      var parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '[]');
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }

  function writeSaved(list) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
      return true;
    } catch (e) {
      return false;
    }
  }

  function isSaved() {
    return readSaved().some(function (entry) {
      return entry && (entry.url === url || entry === url);
    });
  }

  var style = document.createElement('style');
  style.textContent =
    '.t9-job-actions{box-sizing:border-box;background:#F2F4F8;padding:18px 24px 4px}' +
    '.t9-job-actions-inner{box-sizing:border-box;max-width:1100px;margin:0 auto;display:flex;flex-wrap:wrap;gap:10px}' +
    '.t9-job-action{box-sizing:border-box;flex:1 1 180px;min-height:48px;display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:12px 18px;border:2px solid #0B1B3F;border-radius:10px;background:#0B1B3F;color:#FFFFFF;font-family:Inter,system-ui,sans-serif;font-size:15px;font-weight:800;line-height:1.2;text-align:center;text-decoration:none;cursor:pointer}' +
    '.t9-job-action:hover,.t9-job-action:focus-visible{background:#16295A;color:#FFFFFF}' +
    '.t9-job-action:focus-visible{outline:3px solid #FFD21F;outline-offset:2px}' +
    '.t9-job-action-alerts{background:#FFD21F;border-color:#FFD21F;color:#0B1B3F}' +
    '.t9-job-action-alerts:hover,.t9-job-action-alerts:focus-visible{background:#FFE14D;color:#0B1B3F}' +
    '.t9-job-action[aria-pressed="true"]{background:#FFD21F;border-color:#FFD21F;color:#0B1B3F}' +
    '@media (max-width:600px){.t9-job-actions{padding:16px 16px 2px}.t9-job-action{flex:1 1 140px;padding:12px 10px}}';
  document.head.appendChild(style);

  var bar = document.createElement('div');
  bar.className = 't9-job-actions';
  bar.setAttribute('aria-label', 'Job actions');

  var inner = document.createElement('div');
  inner.className = 't9-job-actions-inner';

  var saveBtn = document.createElement('button');
  saveBtn.type = 'button';
  saveBtn.className = 't9-job-action';

  function renderSave() {
    var saved = isSaved();
    saveBtn.textContent = saved ? '\u2665 Saved' : '\u2661 Save job';
    saveBtn.setAttribute('aria-pressed', saved ? 'true' : 'false');
    saveBtn.setAttribute('aria-label', saved ? 'Remove this job from saved jobs' : 'Save this job');
  }

  /* Closing date and place, for the saved-jobs list: the JSON-LD posting
     rarely carries them on this site, so fall back to the page's own
     "Closes 8 Jan 2027" wording. Best-effort only. */
  function scrapeCloses() {
    if (posting.validThrough) {
      var d = new Date(posting.validThrough);
      if (!isNaN(d.getTime())) {
        var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        return 'Closes ' + d.getDate() + ' ' + months[d.getMonth()] + ' ' + d.getFullYear();
      }
    }
    var meta = document.querySelector('meta[name="description"]');
    var text = (meta && meta.getAttribute('content')) || (document.body && document.body.textContent) || '';
    var m = /Closes \d{1,2} [A-Za-z]+ \d{4}/.exec(text);
    return m ? m[0] : '';
  }

  function scrapePlace() {
    var loc = posting.jobLocation;
    var addr = loc && (Array.isArray(loc) ? loc[0] : loc).address;
    if (addr) return addr.addressLocality || addr.addressRegion || '';
    return '';
  }

  saveBtn.addEventListener('click', function () {
    var list = readSaved().filter(function (entry) {
      return entry && entry.url !== url && entry !== url;
    });
    if (!isSaved()) {
      list.push({
        url: url, title: title, org: org,
        place: scrapePlace(), closes: scrapeCloses(),
        savedAt: new Date().toISOString()
      });
    }
    writeSaved(list);
    renderSave();
  });
  renderSave();

  var shareBtn = document.createElement('button');
  shareBtn.type = 'button';
  shareBtn.className = 't9-job-action';
  shareBtn.textContent = 'Share';
  shareBtn.addEventListener('click', function () {
    var whatsapp = 'https://wa.me/?text=' + encodeURIComponent(title + ' ' + url);
    if (navigator.share) {
      navigator.share({ title: title, text: title, url: url }).catch(function (err) {
        // User cancelling the share sheet is not an error; anything else
        // falls back to WhatsApp.
        if (!err || err.name !== 'AbortError') {
          window.open(whatsapp, '_blank', 'noopener');
        }
      });
    } else {
      window.open(whatsapp, '_blank', 'noopener');
    }
  });

  var alertsLink = document.createElement('a');
  alertsLink.className = 't9-job-action t9-job-action-alerts';
  alertsLink.href = buildAlertsUrl(title, org);
  alertsLink.textContent = 'Email me jobs like this';

  inner.appendChild(saveBtn);
  inner.appendChild(shareBtn);
  inner.appendChild(alertsLink);
  bar.appendChild(inner);

  var hero = document.querySelector('section.t9-hero') || document.querySelector('.t9-hero');
  if (hero && hero.parentNode) {
    hero.parentNode.insertBefore(bar, hero.nextSibling);
  } else {
    var footer = document.querySelector('footer');
    if (footer && footer.parentNode) {
      footer.parentNode.insertBefore(bar, footer);
    } else if (document.body) {
      document.body.appendChild(bar);
    }
  }

  window.T9JobActions = {
    deriveAlertParams: deriveAlertParams,
    buildAlertsUrl: buildAlertsUrl
  };
})();

/* Universal search loader (24 Dec 2026): job pages load this file, so the
   sitewide search bar rides along without editing 813 job pages. */
(function () {
  if (window.__t9Search || document.querySelector('script[src="/t9-search.js"]')) return;
  var s = document.createElement('script');
  s.src = '/t9-search.js'; s.defer = true;
  document.head.appendChild(s);
})();

/* Cookie consent loader (30 Dec 2026): this shared file rides along on most
   pages, so the cookie banner and consent-gated Analytics load sitewide
   without editing every page. Pages that load /cookie-consent.js directly
   are skipped. */
(function () {
  if (window.__t9ConsentLoader || document.querySelector('script[src="/cookie-consent.js"]')) return;
  window.__t9ConsentLoader = true;
  var s = document.createElement('script');
  s.src = '/cookie-consent.js'; s.defer = true;
  document.head.appendChild(s);
})();
