/* Closing This Week rail — Triple 9 Careers (1 Jan 2027).
   Populates every [data-t9cw-list] container from the live jobs feed with
   the jobs whose verified closing date falls within the next 7 days
   (today included), soonest first, capped per container (data-cap,
   default 8). Only the first 3 cards show by default; when more than 3
   qualify, a gold "See more" button (built by this script, so both pages
   behave identically) folds the rest out in place and toggles to
   "See less". The wrapping [data-t9cw-section] starts hidden and is only
   revealed when at least one job qualifies, so the rail never shows
   empty and never goes stale — it is rebuilt from the feed on every
   page load. Closing-date parsing matches the homepage feed exactly. */
(function () {
  var FEED_URL = (typeof window !== 'undefined' && window.T9_JOBS_URL) ||
    'https://triple9careers.co.uk/feed.php?f=jobs.json';
  var MONTHS = { jan: 0, feb: 1, mar: 2, apr: 3, may: 4, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, nov: 10, dec: 11 };
  var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  function closesDate(job) {
    if (!job || typeof job.closes !== 'string') return null;
    var m = /^\s*Closes (\d{1,2})[ -]([A-Za-z]+),?[ -](\d{4})\s*$/.exec(job.closes);
    if (!m) return null;
    var month = MONTHS[m[2].slice(0, 3).toLowerCase()];
    if (month === undefined) return null;
    var d = new Date(Number(m[3]), month, Number(m[1]));
    if (d.getFullYear() !== Number(m[3]) || d.getMonth() !== month || d.getDate() !== Number(m[1])) return null;
    return d;
  }

  /* Manual listings stay visible only through their review date — same
     rule as config.js (T9_isJobWithinReview) so the rail never promotes
     a listing the rest of the site has already retired. */
  function withinReview(job) {
    if (typeof window !== 'undefined' && typeof window.T9_isJobWithinReview === 'function') {
      try { return window.T9_isJobWithinReview(job); } catch (e) { /* fall through */ }
    }
    if (!job || !Object.prototype.hasOwnProperty.call(job, 'manualReviewUntil')) return true;
    var value = typeof job.manualReviewUntil === 'string' ? job.manualReviewUntil.trim() : '';
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    var year, month, day;
    if (m) { year = Number(m[1]); month = Number(m[2]); day = Number(m[3]); }
    else if ((m = /^(\d{1,2})[ -]([A-Za-z]+),?[ -](\d{4})$/.exec(value))) {
      var mo = MONTHS[m[2].slice(0, 3).toLowerCase()];
      if (mo === undefined) return false;
      day = Number(m[1]); month = mo + 1; year = Number(m[3]);
    } else return false;
    var iso = year + '-' + ('0' + month).slice(-2) + '-' + ('0' + day).slice(-2);
    var parts = new Intl.DateTimeFormat('en-GB-u-ca-gregory-nu-latn', {
      timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(new Date());
    var get = function (t) { return parts.find(function (p) { return p.type === t; }).value; };
    var todayIso = get('year') + '-' + get('month') + '-' + get('day');
    return iso >= todayIso;
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function pillLabel(d, today0) {
    var base = DAYS[d.getDay()] + ' ' + d.getDate() + ' ' + MON[d.getMonth()];
    var diff = Math.round((d - today0) / 86400000);
    if (diff === 0) return 'Closes today · ' + base;
    if (diff === 1) return 'Closes tomorrow · ' + base;
    return 'Closes ' + base;
  }

  var INITIAL_VISIBLE = 3;

  var CSS = '.t9cw-list{display:flex;flex-direction:column;gap:10px}' +
    '@media(min-width:820px){.t9cw-list.t9cw-cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}}' +
    '.t9cw-list .t9cw-extra{display:none}' +
    '.t9cw-list[data-t9cw-expanded="1"] .t9cw-extra{display:flex;animation:t9cwIn .35s ease both}' +
    '@keyframes t9cwIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}' +
    '.t9cw-toggle-wrap{text-align:center;margin-top:14px}' +
    '.t9cw-toggle{background:#FFD21F;color:#0B1B3F;border:0;cursor:pointer;font:800 14px Inter,sans-serif;padding:12px 24px;border-radius:999px}' +
    '.t9cw-toggle:hover{filter:brightness(.96)}' +
    '.t9cw-toggle .t9cw-chev{font-weight:900;margin-left:2px}' +
    '.t9cw-card{background:#fff;border-radius:14px;padding:16px 18px;display:flex;justify-content:space-between;gap:14px;align-items:center;box-shadow:0 1px 4px rgba(11,27,63,.08);text-align:left}' +
    '.t9cw-card h3{margin:0 0 4px;font:700 17px Inter,sans-serif;color:#0B1B3F}' +
    '.t9cw-card h3 a{color:inherit;text-decoration:none}' +
    '.t9cw-card h3 a:hover{text-decoration:underline}' +
    '.t9cw-meta{font:500 14px Inter,sans-serif;color:#475569}' +
    '.t9cw-pay{font:700 14px Inter,sans-serif;color:#1450D2;margin:2px 0 9px}' +
    '.t9cw-pill{display:inline-block;background:#FFD21F;color:#0B1B3F;border-radius:999px;padding:6px 12px;font:800 13px Inter,sans-serif;white-space:nowrap}' +
    '.t9cw-apply{background:#FFD21F;color:#0B1B3F;font:800 14px Inter,sans-serif;padding:12px 18px;border-radius:10px;text-decoration:none;white-space:nowrap}' +
    '@media(max-width:600px){.t9cw-card{flex-direction:column;align-items:flex-start}.t9cw-apply{width:100%;text-align:center;box-sizing:border-box}}';

  var picked = null;
  var today0 = null;

  function renderInto() {
    if (!picked || !picked.length) return;
    document.querySelectorAll('[data-t9cw-list]').forEach(function (list) {
      var section = list.closest('[data-t9cw-section]');
      var wiped = !list.children.length || (section && section.hidden);
      if (!wiped) return;
      list.classList.add('t9cw-list');
      var cap = parseInt(list.getAttribute('data-cap') || '8', 10);
      if (!(cap > 0)) cap = 8;
      var items = picked.slice(0, cap);
      list.removeAttribute('data-t9cw-expanded');
      list.innerHTML = items.map(function (p, i) {
        var j = p.job;
        var extra = i >= INITIAL_VISIBLE;
        return '<article class="t9cw-card' + (extra ? ' t9cw-extra' : '') + '"' +
          (extra ? ' style="animation-delay:' + ((i - INITIAL_VISIBLE) * 45) + 'ms"' : '') +
          '><div><h3><a href="' + esc(j.url) + '" target="_blank" rel="noopener">' +
          esc(j.title) + '</a></h3><div class="t9cw-meta">' + esc(j.org) + ' · ' + esc(j.place) + '</div>' +
          (j.pay ? '<div class="t9cw-pay">' + esc(j.pay) + '</div>' : '') +
          '<span class="t9cw-pill">' + esc(pillLabel(p.date, today0)) + '</span></div>' +
          '<a class="t9cw-apply" href="' + esc(j.url) + '" target="_blank" rel="noopener">View &amp; apply</a></article>';
      }).join('');
      /* Fold-out toggle: only the first INITIAL_VISIBLE cards show until
         the visitor asks for more. The button is built here (not in the
         page HTML) so homepage and jobs page behave identically. No
         button at all when there is nothing more to fold out. */
      var host = section || list.parentNode;
      if (host) {
        var stale = host.querySelector('.t9cw-toggle-wrap');
        if (stale) stale.remove();
        if (items.length > INITIAL_VISIBLE) {
          var wrap = document.createElement('div');
          wrap.className = 't9cw-toggle-wrap';
          var btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 't9cw-toggle';
          btn.setAttribute('aria-expanded', 'false');
          var setLabel = function (expanded) {
            btn.innerHTML = expanded
              ? 'See less <span class="t9cw-chev">&#9652;</span>'
              : 'See more <span class="t9cw-chev">&#9662;</span>';
          };
          setLabel(false);
          btn.addEventListener('click', function () {
            var expanded = list.getAttribute('data-t9cw-expanded') === '1';
            if (expanded) {
              list.removeAttribute('data-t9cw-expanded');
              btn.setAttribute('aria-expanded', 'false');
              setLabel(false);
            } else {
              list.setAttribute('data-t9cw-expanded', '1');
              btn.setAttribute('aria-expanded', 'true');
              setLabel(true);
            }
          });
          wrap.appendChild(btn);
          list.parentNode.insertBefore(wrap, list.nextSibling);
        }
      }
      if (section) { section.hidden = false; section.style.display = ''; }
    });
  }

  function init() {
    if (!document.querySelector('[data-t9cw-list]') || typeof fetch !== 'function') return;
    var style = document.createElement('style');
    style.id = 't9cw-style';
    style.textContent = CSS;
    document.head.appendChild(style);
    fetch(FEED_URL, { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
      var jobs = (d && Array.isArray(d.jobs)) ? d.jobs : [];
      today0 = new Date(); today0.setHours(0, 0, 0, 0);
      var in7 = new Date(today0); in7.setDate(in7.getDate() + 7);
      picked = [];
      jobs.forEach(function (j) {
        if (!withinReview(j)) return;
        var cd = closesDate(j);
        if (cd && cd >= today0 && cd <= in7) picked.push({ job: j, date: cd });
      });
      picked.sort(function (a, b) { return a.date - b.date; });
      if (!picked.length) { picked = null; return; }
      renderInto();
      /* The homepage re-renders its app root from a template when its own
         feed state changes, which can reset this rail to its hidden, empty
         template state. Watch for that and re-populate if it happens. */
      if (typeof MutationObserver === 'function') {
        var queued = false;
        var mo = new MutationObserver(function () {
          if (queued) return;
          queued = true;
          setTimeout(function () { queued = false; renderInto(); }, 60);
        });
        mo.observe(document.documentElement, {
          childList: true, subtree: true, attributes: true,
          attributeFilter: ['hidden', 'style']
        });
      }
    }).catch(function () { /* Feed unavailable: rail stays hidden. */ });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
