/* Triple 9 universal search (24 Dec 2026).
   One search bar on every page: pages, categories, tools, live jobs,
   deals, discount codes and CJS offence codes (sounds-like / misspellings).
   Index: /search-index.json (rebuild: universal-search build_index.py).
   Jobs are fetched live from the feed so they are never stale. */
(function () {
  'use strict';
  if (window.__t9Search) return;
  window.__t9Search = true;

  var CSS = ''
    + 'html,body{overflow-x:clip}'
    + '/* t9-chrome-shield 25 Dec: menu/footer contrast, centred headers */'
    + '[hidden]{display:none!important}body>header[style*=background]{padding:0!important;margin:0!important}footer[data-t9-footer-c]{padding:0!important;margin:0!important}body>header[style*=background]>div{gap:8px!important}body>header[style*=background] a[aria-label*=home] img{height:32px!important;width:auto!important;max-width:110px!important;object-fit:contain!important}p.t9-page-note{color:#C7D3EA!important;background:#0B1B3F!important;padding:14px 18px!important;text-align:center!important}p.t9-page-note a{color:#B9D6FF!important}@media(max-width:400px){body>header[style*=background]>div{padding:12px 14px!important;gap:6px!important}body>header[style*=background] a[aria-label*=home] img{height:28px!important;max-width:92px!important}}'
    + 'body h1,body h2,body h3,body h4,body h5,body h6{text-align:center!important}body .t9-job h3,body article.job h3,body .dp-job h3,body .card.job h3{text-align:left!important}header .t9-subnav a{color:#FFFFFF!important}header .t9-dd>nav.t9-pnav .t9-pnav-title{color:#FFFFFF!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-eyebrow{color:#7DD3FC!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-gh{color:#FFD21F!important;text-align:center!important;justify-content:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-gh::after{display:none!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt{align-items:center!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt strong{color:#FFFFFF!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt small{color:#C7D3EA!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-search{background:#0B1B3F!important}header .t9-dd>nav.t9-pnav .t9-pnav-search input{background:transparent!important;color:#FFFFFF!important;border:0!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-search input::placeholder{color:#A9BAD6!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-close{color:#FFFFFF!important;background:#0B1B3F!important}header .t9-dd>nav.t9-pnav .t9-pnav-foot,header .t9-dd>nav.t9-pnav .t9-pnav-none{color:#C7D3EA!important;text-align:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-foot a{color:#E6EDF9!important}footer[data-t9-footer-c]{background:#0B1B3F!important;color:#E6EDF9!important;text-align:center!important}footer[data-t9-footer-c] span{text-align:center!important}footer[data-t9-footer-c]>div>span>span>span:last-child{text-indent:.62em!important}footer[data-t9-footer-c] nav a{color:#FFFFFF!important}footer[data-t9-footer-c] nav a[href="/support/"]{color:#7CE0A6!important}footer[data-t9-footer-c] p{color:#C7D3EA!important;font-size:12.5px!important;text-align:center!important;margin-left:auto!important;margin-right:auto!important}footer[data-t9-footer-c] p a{color:#B9D6FF!important}.t9-smallprint:has(>div>nav[aria-label="Footer"]){background:#0B1B3F!important;padding:18px 24px!important;margin:0!important}.t9-smallprint:has(>div>nav[aria-label="Footer"])>div>span,.t9-smallprint:has(>div>nav[aria-label="Footer"])>div>nav,.t9-smallprint:has(>div>nav[aria-label="Footer"])>div>p:first-of-type{display:none!important}.t9-smallprint:has(>div>nav[aria-label="Footer"]) p{color:#C7D3EA!important;font-size:12.5px!important;text-align:center!important;margin-left:auto!important;margin-right:auto!important}.t9-smallprint:has(>div>nav[aria-label="Footer"]) a{color:#B9D6FF!important}section[style*="background:#020F26"] h2{color:#FFFFFF!important;text-align:center!important}section[style*="background:#020F26"] p{color:#C7D2E8!important;text-align:center!important}body p.t9-direct-answer{color:#0B1B3F!important}section[style*=\"background:#fff\"] h2,section[style*=\"background:#fff\"] summary,section[style*=\"background:#fff\"] p{color:#0B1B3F!important;text-align:center!important}.t9-next-step h2{color:#FFFFFF!important;text-align:center!important}a[href=\"/emergency-services-jobs-snapshot-2026-12-23/\"],a[href=\"/paramedic-cpd/\"]{color:#B9D6FF!important}'
    + '/* t9-contrast-audit 25 Dec: dark bg = light text, light bg = dark text */body details.sub-block .gist{color:#C7D3EA!important}body .sub-body ol.idcheck li,body .sub-body ol.idcheck strong{color:#E6EDF9!important}body #sec-orders h3{color:#FFFFFF!important}body .tool-section .small.muted,body .tool-section .small.muted strong{color:#C7D3EA!important}body .tile-num{color:#0B1B3F!important;background:#FFD21F!important}body .t9-smallprint{background:#0B1B3F!important;color:#C7D3EA!important}body .t9-smallprint p,body .t9-smallprint .header-note{color:#C7D3EA!important}body .t9-smallprint a{color:#B9D6FF!important}body div.t9-reveal p[style][style][style],body div.t9-reveal p,body div.t9-reveal p strong{color:#24344D!important}body details.t9-sec--navy{background:#0B1B3F!important}body .t9-next-step{background:#0B1B3F!important}body .price-card:not(.featured),body .price-card:not(.featured) h3{color:#0B1B3F!important}body .card .eyebrow{color:#8A6D1F!important}body p.t9-page-note{color:#44557A!important}body p.kick{filter:brightness(.72)}body a.rel span{filter:brightness(.78)}body h2 span.gold{filter:brightness(.82)}body .t9-cta-blue{background:#0369A1!important;color:#FFFFFF!important}body .card-visual.v-travel{background:#01875A!important}body .card-visual.v-food{background:#C2410C!important}'
    + '/* t9-menu-compact 26 Dec: restore previous compact menu rows (stacked cards looked bad), keep Shop */'
    + 'header .t9-dd>nav.t9-pnav{padding:20px 14px 96px!important}header .t9-dd>nav.t9-pnav .t9-pnav-title{font-size:34px!important;margin-bottom:10px!important}header .t9-dd>nav.t9-pnav .t9-pnav-group{max-width:560px!important;margin:16px auto 0!important}header .t9-dd>nav.t9-pnav .t9-pnav-gh{justify-content:center!important;font-size:20px!important;margin-bottom:8px!important}header .t9-dd>nav.t9-pnav a.t9-pnav-row{display:flex!important;flex-direction:row!important;align-items:center!important;gap:12px!important;padding:10px 14px!important;margin:0 0 7px!important;min-height:0!important;text-align:left!important;background:#0B1B3F!important;border:1px solid #22355E!important;border-radius:14px!important;box-shadow:none!important}header .t9-dd>nav.t9-pnav a.t9-pnav-row>svg{display:none!important}header .t9-dd>nav.t9-pnav .t9-pnav-ico{width:36px!important;height:36px!important;min-width:36px!important;flex:0 0 36px!important;font-size:17px!important;border-radius:50%!important;display:flex!important;align-items:center!important;justify-content:center!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt{flex:1!important;min-width:0!important;display:flex!important;flex-direction:column!important;align-items:flex-start!important;text-align:left!important;gap:1px!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt strong{font-size:16px!important;line-height:1.25!important;text-transform:none!important;text-align:left!important}header .t9-dd>nav.t9-pnav .t9-pnav-txt small{font-size:13px!important;line-height:1.3!important;text-transform:none!important;text-align:left!important}header .t9-dd>nav.t9-pnav .t9-pnav-chev{font-size:22px!important;line-height:1!important;margin-left:auto!important}'
    + 'img,video,iframe{max-width:100%}img,video{height:auto}'
    + 'table{max-width:100%}pre{max-width:100%;overflow-x:auto}'
    + 'body{overflow-wrap:break-word}'
    + '@media(max-width:700px){[style*="minmax(300px"]{grid-template-columns:minmax(0,1fr)!important}}'
    + '.t9us{display:none;background:#071633;border-bottom:3px solid #FFD21F;padding:12px 16px;font-family:Inter,system-ui,Arial,sans-serif;position:relative;z-index:60}'
    + '.t9us.open{display:block}'
    + '.t9-nav-toolbox-btn+.t9-nav-search-btn{margin-left:10px!important}'
    + '.t9us-in{max-width:1240px;margin:0 auto;position:relative}'
    + '.t9us-box{display:flex;align-items:center;gap:10px;background:#0B1B3F;border:2px solid #38BDF8;border-radius:14px;padding:0 16px;min-height:54px}'
    + '.t9us-box svg{width:22px;height:22px;flex:0 0 auto;color:#FFD21F}'
    + '.t9us-box input{flex:1;min-width:0;background:none;border:0;outline:0;color:#fff;font:600 16px Inter,system-ui,Arial,sans-serif;min-height:50px}'
    + '.t9us-box input::placeholder{color:#8FA3C8}'
    + '.t9us-clear{background:none;border:0;color:#C7D3EA;font-size:22px;cursor:pointer;padding:6px;display:none}'
    + '.t9us-panel{position:absolute;left:0;right:0;top:calc(100% + 8px);background:#fff;border-radius:16px;box-shadow:0 24px 60px rgba(3,10,30,.45);overflow:hidden;display:none;max-height:min(72vh,640px);overflow-y:auto;text-align:left}'
    + '.t9us-panel.open{display:block}'
    + '.t9us-head{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 16px 6px}'
    + '.t9us-head b{color:#0B1B3F;font-size:13px;letter-spacing:.07em;text-transform:uppercase}'
    + '.t9us-allcjs{background:#FFD21F;color:#0B1B3F;font-weight:800;font-size:13px;padding:8px 12px;border-radius:999px;text-decoration:none;white-space:nowrap}'
    + '.t9us-row{display:flex;gap:10px;align-items:flex-start;padding:10px 16px;text-decoration:none;border-top:1px solid #EDF1F8}'
    + '.t9us-row:hover,.t9us-row.sel{background:#F2F6FF}'
    + '.t9us-pill{flex:0 0 auto;font-size:11px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;padding:4px 8px;border-radius:999px;margin-top:2px}'
    + '.t9us-pill.cjs{background:#0B1B3F;color:#FFD21F}.t9us-pill.charge{background:#FFD21F;color:#0B1B3F}.t9us-pill.tool{background:#E0F2FE;color:#075985}'
    + '.t9us-pill.page{background:#EEF2FF;color:#3730A3}.t9us-pill.job{background:#DCFCE7;color:#166534}'
    + '.t9us-pill.deal{background:#FFE4E6;color:#9F1239}.t9us-pill.code{background:#FEF3C7;color:#92400E}'
    + '.t9us-t{color:#0B1B3F;font-weight:700;font-size:15.5px;line-height:1.3}'
    + '.t9us-s{color:#5A6B8C;font-size:13px;line-height:1.35;margin-top:1px}'
    + '.t9us-cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:6px 16px 14px}'
    + '.t9us-cat{background:#F2F6FF;border:1.5px solid #D9E1F0;border-radius:12px;padding:10px 12px;text-decoration:none}'
    + '.t9us-cat b{display:block;color:#0B1B3F;font-size:14.5px}.t9us-cat span{color:#5A6B8C;font-size:12.5px;line-height:1.3;display:block;margin-top:2px}'
    + '.t9us-cat:hover{border-color:#38BDF8}'
    + '.t9us-note{padding:12px 16px;color:#5A6B8C;font-size:14px}'
    + '.t9us-hero{z-index:200;text-align:left}'
    + '@media(max-width:820px){.t9us{padding:10px 12px}.t9us-cats{grid-template-columns:1fr 1fr}}';

  var ALIASES = { cgs: 'cjs', offence: 'offence', offenses: 'offence', assualt: 'assault', burgalry: 'burglary',
    theftt: 'theft', curries: 'currys', buts: 'boots', argo: 'argos', amazn: 'amazon', myprotien: 'myprotein',
    penison: 'pension', salery: 'salary', vacancys: 'vacancies', toolbx: 'toolbox', custady: 'custody' };
  var OFFENCE_TERMS = /offence|offense|cjs|assault|burglary|theft|robbery|affray|arson|fraud|drink|drug|weapon|knife|harass|stalking|damage|public order|shoplift|possession|supply|rape|sexual|murder|manslaughter|kidnap|blackmail|pervert|dangerous driving|speeding|no insurance|disqualified/;

  function norm(s) { return (s || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim(); }
  function sound(s) { return norm(s).replace(/ph/g, 'f').replace(/c(?=[aou])/g, 'k').replace(/[^a-z]/g, '').replace(/(.)\1+/g, '$1').replace(/[aeiou]/g, ''); }
  function lev(a, b) {
    if (Math.abs(a.length - b.length) > 3) return 99;
    var d = [], i, j;
    for (j = 0; j <= b.length; j++) d[j] = j;
    for (i = 1; i <= a.length; i++) { var p = d[0]; d[0] = i;
      for (j = 1; j <= b.length; j++) { var t = d[j]; d[j] = Math.min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] !== b[j - 1] ? 1 : 0)); p = t; } }
    return d[b.length];
  }
  function termScore(term, words, text) {
    if (text.indexOf(term) > -1) return 10;
    var best = 0, st = sound(term);
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      if (w.indexOf(term) === 0 || term.indexOf(w) === 0) best = Math.max(best, 7);
      else if (term.length >= 4 && w[0] === term[0] && lev(term, w) <= Math.max(1, Math.floor(w.length / 4))) best = Math.max(best, 6);
      else if (st.length > 2 && w[0] === term[0] && sound(w) === st) best = Math.max(best, 6);
      else if (st.length > 3 && sound(w).indexOf(st) === 0) best = Math.max(best, 4);
    }
    return best;
  }
  function score(query, entry) {
    var q = norm(query); if (!q) return 0;
    var title = norm(entry[1]), text = norm(entry[1] + ' ' + entry[2] + ' ' + entry[4]);
    var words = text.split(' '), terms = q.split(' ').map(function (t) { return ALIASES[t] || t; });
    var total = 0;
    for (var i = 0; i < terms.length; i++) {
      var s = termScore(terms[i], words, text);
      if (!s) return 0;
      total += s;
      if (title.indexOf(terms[i]) > -1) total += 6;
      if (title.indexOf(terms[i]) === 0) total += 4;
    }
    if (title.indexOf(q) > -1) total += 12;
    /* Offence pairing (1 Jan 2027): an exact CJS code puts its own CJS
       entry top of the codes group and its "Am I Charging This?" pair top
       of the charging group; an exact keyword token (e.g. the alias
       "abh") lifts the genuine CJS rows above fuzzy lookalikes. */
    if (entry[0] === 'cjs') {
      var cm = /—\s*([a-z]{2}\d{3,})\s*$/i.exec(entry[1]);
      if (cm && norm(cm[1]) === q) total += 40;
      else if (q.length >= 3 && (' ' + norm(entry[4]) + ' ').indexOf(' ' + q + ' ') > -1) total += 15;
    }
    if (entry[0] === 'charge' && q.length >= 3 && (' ' + norm(entry[4]) + ' ').indexOf(' ' + q + ' ') > -1) total += 25;
    if (entry[0] === 'tool') total += 3;
    return total;
  }

  var index = null, jobs = null, loading = null;
  function load() {
    if (loading) return loading;
    loading = Promise.all([
      fetch('/search-index.json').then(function (r) { return r.json(); }).catch(function () { return { entries: [], categories: [] }; }),
      fetch('/feed.php?f=jobs.json').then(function (r) { return r.json(); }).catch(function () { return { jobs: [] }; })
    ]).then(function (res) {
      index = res[0];
      jobs = (res[1].jobs || []).map(function (j) {
        return ['job', j.title + (j.org ? ' — ' + j.org : ''),
          'Job · ' + [j.place, j.pay, j.closes].filter(Boolean).join(' · '),
          j.url, (j.cat || '') + ' ' + (j.place || '')];
      });
      return true;
    });
    return loading;
  }

  function esc(s) { return String(s || '').replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  var LABEL = { cjs: 'CJS code', charge: 'Am I Charging This?', tool: 'Tool', page: 'Page', job: 'Job', deal: 'Deal', code: 'Code' };

  function build() {
    if (document.querySelector('.t9us')) return;
    var style = document.createElement('style'); style.id = 't9us-css'; style.textContent = CSS;
    document.head.appendChild(style);

    var wrap = document.createElement('div');
    wrap.className = 't9us';
    wrap.innerHTML = '<div class="t9us-in"><div class="t9us-box">'
      + '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg>'
      + '<input type="search" id="t9us-input" placeholder="Search jobs, tools, deals, codes, offences…" aria-label="Search Triple 9 — jobs, tools, deals, codes and offences" autocomplete="off">'
      + '<button type="button" class="t9us-clear" aria-label="Clear search">×</button></div>'
      + '<div class="t9us-panel" id="t9us-panel" role="listbox" aria-label="Search results"></div></div>';

    var header = document.querySelector('header');
    if (header && header.parentNode) header.parentNode.insertBefore(wrap, header.nextSibling);
    else document.body.insertBefore(wrap, document.body.firstChild);

    var input = wrap.querySelector('input'), panel = wrap.querySelector('.t9us-panel'),
        clear = wrap.querySelector('.t9us-clear'), sel = -1;

    function rows() { return Array.prototype.slice.call(panel.querySelectorAll('.t9us-row')); }
    function setSel(n) {
      var r = rows(); sel = Math.max(-1, Math.min(n, r.length - 1));
      r.forEach(function (el, i) { el.classList.toggle('sel', i === sel); });
      if (sel >= 0) r[sel].scrollIntoView({ block: 'nearest' });
    }
    function browse() {
      load().then(function () {
        if (input.value.trim()) return;
        var cats = (index && index.categories) || [];
        panel.innerHTML = '<div class="t9us-head"><b>Explore Triple 9</b></div><div class="t9us-cats">'
          + cats.map(function (c) {
              return '<a class="t9us-cat" href="' + esc(c[1]) + '"><b>' + esc(c[0]) + '</b><span>' + esc(c[2]) + '</span></a>';
            }).join('') + '</div>';
        panel.classList.add('open');
      });
    }
    function render(q, targetPanel) {
      targetPanel = targetPanel || panel;
      var all = (index ? index.entries : []).concat(jobs || []);
      var scored = [];
      for (var i = 0; i < all.length; i++) {
        var s = score(q, all[i]);
        if (s) scored.push([s, all[i]]);
      }
      scored.sort(function (a, b) { return b[0] - a[0]; });
      var offencey = OFFENCE_TERMS.test(norm(q).split(' ').map(function (t) { return ALIASES[t] || t; }).join(' ')) || scored.some(function (x) { return x[1][0] === 'cjs' && x[0] >= 22; });
      var groups = offencey
        ? [['cjs', 'CJS offence codes'], ['charge', 'Am I Charging This?'], ['page', 'Pages & categories'], ['tool', 'Tools'], ['job', 'Jobs'], ['deal', 'Deals'], ['code', 'Discount codes']]
        : [['page', 'Pages & categories'], ['tool', 'Tools'], ['charge', 'Am I Charging This?'], ['job', 'Jobs'], ['cjs', 'CJS offence codes'], ['deal', 'Deals'], ['code', 'Discount codes']];
      var htmlOut = '', shown = 0;
      groups.forEach(function (g) {
        var items = scored.filter(function (x) { return x[1][0] === g[0]; }).slice(0, g[0] === 'cjs' ? 6 : 5);
        if (!items.length) return;
        htmlOut += '<div class="t9us-head"><b>' + g[1] + '</b>'
          + (g[0] === 'cjs' ? '<a class="t9us-allcjs" href="/sergeants-toolbox/#cjs-codes">See all CJS codes</a>' : '')
          + '</div>';
        items.forEach(function (x) {
          var e = x[1], ext = /^https?:/.test(e[3]);
          htmlOut += '<a class="t9us-row" role="option" href="' + esc(e[3]) + '"'
            + (ext ? ' target="_blank" rel="nofollow sponsored noopener"' : '') + '>'
            + '<span class="t9us-pill ' + e[0] + '">' + LABEL[e[0]] + '</span>'
            + '<span><span class="t9us-t">' + esc(e[1]) + '</span>'
            + '<span class="t9us-s" style="display:block">' + esc(e[2]) + '</span></span></a>';
          shown++;
        });
      });
      if (!shown) {
        htmlOut = '<div class="t9us-note">Nothing found for “' + esc(q) + '” — try a shorter word, '
          + 'or browse a category below.</div><div class="t9us-cats">'
          + ((index && index.categories) || []).map(function (c) {
              return '<a class="t9us-cat" href="' + esc(c[1]) + '"><b>' + esc(c[0]) + '</b><span>' + esc(c[2]) + '</span></a>';
            }).join('') + '</div>';
      }
      targetPanel.innerHTML = htmlOut;
      targetPanel.classList.add('open');
      sel = -1;
    }
    var timer = null;
    input.addEventListener('focus', function () { load(); if (!input.value.trim()) browse(); });
    input.addEventListener('input', function () {
      clear.style.display = input.value ? 'block' : 'none';
      clearTimeout(timer);
      var q = input.value.trim();
      if (q.length < 2) { browse(); return; }
      timer = setTimeout(function () { load().then(function () { if (input.value.trim() === q) render(q); }); }, 120);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); setSel(sel + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); setSel(sel - 1); }
      else if (e.key === 'Enter') { var r = rows(); if (r[sel]) { e.preventDefault(); r[sel].click(); } }
      else if (e.key === 'Escape') { panel.classList.remove('open'); wrap.classList.remove('open'); }
    });
    clear.addEventListener('click', function () { input.value = ''; clear.style.display = 'none'; input.focus(); browse(); });
    document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) panel.classList.remove('open'); });

    /* Header search icon only: strip hidden until tapped (Owner, 24 Dec). */
    document.addEventListener('click', function (e) {
      var btn = e.target.closest && e.target.closest('.t9-nav-search-btn');
      if (btn) {
        e.preventDefault(); e.stopPropagation();
        if (wrap.classList.contains('open')) {
          wrap.classList.remove('open'); panel.classList.remove('open');
          btn.setAttribute('aria-expanded', 'false');
        } else {
          wrap.classList.add('open');
          btn.setAttribute('aria-expanded', 'true');
          setTimeout(function () { input.focus(); }, 50);
        }
      } else if (!wrap.contains(e.target)) {
        wrap.classList.remove('open');
      }
    }, true);

    var qParam = new URLSearchParams(location.search).get('q');
    if (qParam) { wrap.classList.add('open'); input.value = qParam; clear.style.display = 'block'; load().then(function () { render(qParam); }); }

    /* Homepage "Find your job" keyword box (31 Dec 2026): it only ever
       searched the jobs board, so tools, news, deals and codes typed there
       found nothing. Show the same universal results as a dropdown under
       the form while typing. The form's own Search jobs submit (jobs board
       + location/postcode behaviour) is untouched. Delegated listeners are
       used because the homepage app re-renders the form. */
    var heroPanel = document.createElement('div');
    heroPanel.className = 't9us-panel t9us-hero';
    heroPanel.setAttribute('role', 'listbox');
    heroPanel.setAttribute('aria-label', 'Search the whole site');
    document.body.appendChild(heroPanel);
    var heroInput = null, heroSel = -1, heroTimer = null;
    function heroRows() { return Array.prototype.slice.call(heroPanel.querySelectorAll('.t9us-row')); }
    function heroSetSel(n) {
      var r = heroRows(); heroSel = Math.max(-1, Math.min(n, r.length - 1));
      r.forEach(function (el, i) { el.classList.toggle('sel', i === heroSel); });
      if (heroSel >= 0) r[heroSel].scrollIntoView({ block: 'nearest' });
    }
    function heroPlace() {
      if (!heroInput) return;
      var form = heroInput.closest('form') || heroInput;
      var r = form.getBoundingClientRect();
      heroPanel.style.left = (r.left + window.scrollX) + 'px';
      heroPanel.style.top = (r.bottom + window.scrollY + 8) + 'px';
      heroPanel.style.width = r.width + 'px';
    }
    function heroClose() { heroPanel.classList.remove('open'); heroSel = -1; }
    function heroSearch(el) {
      heroInput = el;
      var q = el.value.trim();
      if (q.length < 2) { heroClose(); return; }
      clearTimeout(heroTimer);
      heroTimer = setTimeout(function () {
        load().then(function () {
          if (!heroInput || heroInput.value.trim() !== q) return;
          heroPlace();
          render(q, heroPanel);
          heroSel = -1;
        });
      }, 120);
    }
    function isHeroInput(el) {
      return el && el.tagName === 'INPUT' && el.getAttribute('name') === 'q' && el.closest && el.closest('#feed form');
    }
    document.addEventListener('input', function (e) { if (isHeroInput(e.target)) heroSearch(e.target); });
    document.addEventListener('focusin', function (e) { if (isHeroInput(e.target)) heroSearch(e.target); });
    document.addEventListener('keydown', function (e) {
      if (!isHeroInput(e.target) || !heroPanel.classList.contains('open')) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); heroSetSel(heroSel + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); heroSetSel(heroSel - 1); }
      else if (e.key === 'Enter') { var r = heroRows(); if (r[heroSel]) { e.preventDefault(); r[heroSel].click(); } }
      else if (e.key === 'Escape') { heroClose(); }
    });
    document.addEventListener('click', function (e) {
      if (heroPanel.classList.contains('open') && !heroPanel.contains(e.target) && !isHeroInput(e.target)) heroClose();
    });
    window.addEventListener('resize', heroClose);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
  else build();
})();

/* Shop link (26 Dec 2026): /shop/ was only in search + sitemap, not linked
   from nav/menu/homepage. Inject one Shop entry into the desktop subnav
   (after Exam prep) and the menu's Jobs & exams group (after Promotion
   exams) on every page loading this script. No duplicates. */
(function () {
  'use strict';
  function addShop() {
    document.querySelectorAll('header .t9-subnav').forEach(function (nav) {
      if (nav.querySelector('a[href="/shop/"]')) return;
      var a = document.createElement('a');
      a.href = '/shop/'; a.textContent = 'Shop';
      var exam = nav.querySelector('a[href="/exam-prep/"]');
      if (exam && exam.nextSibling) nav.insertBefore(a, exam.nextSibling);
      else nav.appendChild(a);
    });
    document.querySelectorAll('header .t9-pnav-group').forEach(function (g) {
      var h = g.querySelector('.t9-pnav-gh');
      if (!h || h.textContent.trim() !== 'Jobs & exams') return;
      if (g.querySelector('a[href="/shop/"]')) return;
      var row = document.createElement('a');
      row.className = 't9-pnav-row'; row.href = '/shop/';
      row.innerHTML = '<span class="t9-pnav-ico" aria-hidden="true">S</span>'
        + '<span class="t9-pnav-txt"><strong>Shop</strong>'
        + '<small>Mock exams, revision guide &amp; flashcards</small></span>'
        + '<span class="t9-pnav-chev" aria-hidden="true">›</span>';
      var exam = g.querySelector('a[href="/exam-prep/"]');
      if (exam && exam.nextSibling) g.insertBefore(row, exam.nextSibling);
      else g.appendChild(row);
    });
    /* Footer Shop link (26 Dec 2026: Shop in the menu everywhere). */
    document.querySelectorAll('footer nav[aria-label="Footer"]').forEach(function (nav) {
      if (nav.querySelector('a[href="/shop/"]')) return;
      var a = document.createElement('a');
      a.href = '/shop/'; a.textContent = 'Shop';
      a.setAttribute('style', 'color:#fff;text-decoration:none');
      var deals = nav.querySelector('a[href="/deals/"]');
      if (deals && deals.nextSibling) nav.insertBefore(a, deals.nextSibling);
      else nav.appendChild(a);
    });
    document.querySelectorAll('.t9-pnav-eyebrow').forEach(function (e) {
      if (e.textContent.indexOf('Shop') === -1) e.textContent = 'Jobs \u00b7 Shop \u00b7 Tools \u00b7 Deals \u00b7 News';
    });
    if (location.pathname === '/shop/' || location.pathname.indexOf('/shop/') === 0) {
      document.querySelectorAll('header .t9-subnav a[href="/shop/"]').forEach(function (a) {
        a.setAttribute('aria-current', 'page');
      });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addShop);
  else addShop();
})();

/* Student Officer + Roadcraft menu rows (27 Dec 2026): both pages were
   only findable via search. Inject compact rows into the main menu groups
   on every page loading this script. No duplicates. */
(function () {
  'use strict';
  function row(href, ico, title, sub) {
    var a = document.createElement('a');
    a.className = 't9-pnav-row'; a.href = href;
    a.innerHTML = '<span class="t9-pnav-ico" aria-hidden="true">' + ico + '</span>'
      + '<span class="t9-pnav-txt"><strong>' + title + '</strong>'
      + '<small>' + sub + '</small></span>'
      + '<span class="t9-pnav-chev" aria-hidden="true">›</span>';
    return a;
  }
  function addRows() {
    document.querySelectorAll('header .t9-pnav-group').forEach(function (g) {
      var h = g.querySelector('.t9-pnav-gh');
      if (!h) return;
      var group = h.textContent.trim();
      if (group === 'Jobs & exams' && !g.querySelector('a[href="/student-officer-guides/"]')) {
        var r = row('/student-officer-guides/', 'S', 'Student Officer Hub',
          'Training school tips, free guide &amp; kit list');
        var shop = g.querySelector('a[href="/shop/"]');
        var exam = g.querySelector('a[href="/exam-prep/"]');
        if (shop) g.insertBefore(r, shop);
        else if (exam && exam.nextSibling) g.insertBefore(r, exam.nextSibling);
        else g.appendChild(r);
      }
      if (group === 'Tools & Toolbox' && !g.querySelector('a[href="/roadcraft-driving-course-tips/"]')) {
        var r2 = row('/roadcraft-driving-course-tips/', 'R', 'Roadcraft Driving Tips',
          'IPSGA, positions P1–P4 &amp; free PDF');
        var toolbox = g.querySelector('a[href="/sergeants-toolbox/"]');
        var tools = g.querySelector('a[href="/tools/"]');
        if (toolbox && toolbox.nextSibling) g.insertBefore(r2, toolbox.nextSibling);
        else if (tools && tools.nextSibling) g.insertBefore(r2, tools.nextSibling);
        else g.appendChild(r2);
      }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addRows);
  else addRows();
})();
