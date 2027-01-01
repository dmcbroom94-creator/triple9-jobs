/* NPPF Exam Prep — Triple 9 Careers. Static single-page app, no backend.
   State lives in localStorage under NPPF_STATE_KEY. Questions load from
   questions.json via fetch; the loader accepts the sample bank (32) or the
   full question bank with no code change.
   Paid access is unlocked with a Gumroad license key (see GUMROAD config
   below and worker-license-verify.js): the key is verified against
   Gumroad's license API, the plan is taken from which Gumroad product the
   key belongs to, and expiry is enforced by this app. No secret key is
   ever shipped in this file. */
(function () {
  'use strict';

  var FREE_LIMIT = 5;
  var MOCK_QUESTIONS = 50;
  var MOCK_MINUTES = 60;
  var QUIZ_QUESTIONS = 10;
  var PASS_BENCHMARK = 0.60; /* practice benchmark only — NOT an official pass mark */
  var STORAGE_KEY = 'nppf_state_v1';
  var SERGEANT_EXAM = new Date(2027, 2, 16);   /* 16 Mar 2027 */
  var INSPECTOR_EXAM = new Date(2027, 4, 11);  /* 11 May 2027 */
  var REGISTRATION_OPENS = new Date(2027, 0, 18); /* 18 Jan 2027 */
  /* NIE sittings 2027 (all Tuesdays, online 08:00-20:00). Countdown rolls
     to the next sitting once one passes. Dates per the NIE candidate
     handbook 2027 via PolicePay — re-verify against college.police.uk
     before launch (the College page still showed 2026 dates on 29 Nov 2026). */
  var NIE_EXAMS = [
    { exam: new Date(2027, 2, 2), regOpens: '6 January 2027', regCloses: '6pm 3 February 2027' },
    { exam: new Date(2027, 5, 8), regOpens: '7 April 2027', regCloses: '6pm 12 May 2027' },
    { exam: new Date(2027, 8, 7), regOpens: '14 July 2027', regCloses: '6pm 11 August 2027' },
    { exam: new Date(2027, 10, 16), regOpens: '15 September 2027', regCloses: '6pm 20 October 2027' }
  ];
  var NIE_MOCK_QUESTIONS = 80;   /* real NIE: 80 questions */
  var NIE_MOCK_MINUTES = 120;    /* real NIE: 120 minutes */
  var NIE_PASS_MARK = 0.557;     /* real NIE pass mark: 55.7% — 39/70 scored */
  /* NIE mock draw in the exam's proportions (Sep 2026 scored split 30/19/11/10 of 70). */
  var NIE_MOCK_TOPICS = { 'Powers and Procedures': 34, 'Serious Crime': 22, 'Property Offences': 13, 'Sexual Offences': 11 };
  /* ---------- Gumroad license-key unlock ----------
     Buyer flow: buy on Gumroad -> Gumroad emails a license key -> buyer
     pastes the key in the app (pricing view or paywall) -> the app verifies
     it against Gumroad's license API and unlocks the plan that key belongs
     to. Each tier is a SEPARATE Gumroad product with its own product_id,
     so the product the key verifies against tells the app which tier and
     which expiry rule apply. No Gumroad products exist yet: the product_id
     values below are PLACEHOLDERS. Replace them with the real product IDs
     (Gumroad product page > Content > License key block) once created
     the products. Until then every real-key verification fails closed.
     Endpoint (researched 29 Nov 2026, verified live the same day):
     POST https://api.gumroad.com/v2/licenses/verify, form fields
     product_id, license_key, increment_uses_count ('true'/'false').
     Success: {success:true, uses:N, purchase:{email, product_name,
     refunded, chargebacked, disputed, dispute_won, ...}}. Failure (unknown
     key, disabled key, revoked access): HTTP 404, {success:false,
     message:"That license does not exist for the provided product."}.
     The response's `purchase` object DOES carry the purchase date:
     `purchase.created_at` (ISO string, e.g. "2024-09-22T12:36:37Z") and
     `purchase.sale_timestamp` — confirmed from Gumroad's license docs and
     independent client libraries (go-gumroad, Russkyc.GumroadLicensing),
     29 Nov 2026. The app reads `purchase.created_at` (falling back to
     `sale_timestamp`) and anchors expiry to it, so expiry is exact and
     stable across devices — a buyer activating a month after purchase
     does NOT gain a month, and re-entering the key on a new device does
     NOT re-anchor expiry. All three tiers expire a fixed time after the
     PURCHASE date (3, 6 or 12 months); there is no sitting-date expiry.
     CORS: api.gumroad.com returns access-control-allow-origin: * (checked
     29 Nov 2026), so a direct browser call works. The app still prefers
     the Cloudflare Worker proxy (worker-license-verify.js) when
     verifyUrl is set, because it keeps all Gumroad traffic on one
     same-origin endpoint and allowlists the three real product IDs.
     The Worker needs NO secret at all — the verify response already
     carries the purchase date, so the old sale-date lookup is gone. */
  /* Pricing (confirmed 29 Nov 2026): one-time payments only, three
     tiers, same for Sergeant, Inspector and NIE — 3 months £19.99,
     6 months £27.99, 12 months £39.99. Access runs from the purchase date. */
  var GUMROAD = {
    products: {
      '12-month': { productId: '-MIn2tgO7jXm2CQJgk6MSw==', label: '12 months access — £39.99', months: 12 },
      '6-month': { productId: '1t3u7SfH14xn7cvOPefJ5g==', label: '6 months access — £27.99', months: 6 },
      '3-month': { productId: 'g65c4Sug-LyHgqXLYMIUsA==', label: '3 months access — £19.99', months: 3 }
    },
    verifyUrl: 'https://nppf-exam-prep-verify.zolosmedia.workers.dev/verify', /* Worker proxy, deployed 29 Nov 2026. Empty = call api.gumroad.com directly. */
    verifyDirect: 'https://api.gumroad.com/v2/licenses/verify',
    maxUses: 10, /* Soft sharing cap on Gumroad's uses counter (see README). Re-checks never increment. */
    /* KEY RELIABILITY — cache-first (29 Nov 2026, the requirement):
       after the FIRST successful verification the key, tier and expiry
       are cached in the buyer's browser and trusted WITHOUT calling
       Gumroad on every visit, so a genuine in-date key works offline and
       is never locked out by a brief Gumroad outage. Gumroad is only
       re-contacted when the stored expiry is within reverifyWithinDays
       days (approaching) or has passed — see reverifyStoredLicense(). */
    reverifyWithinDays: 7,
    /* TEST KEY MODE — preview only, clearly marked, not a backdoor.
       Test keys are validated locally, NEVER sent to Gumroad, and only
       accepted when the app runs on a preview host (see isPreviewHost).
       They never work on triple9careers.co.uk. One key per tier; the
       expiry runs tier-months from the day the key is entered. The old
       demo-key path was removed 29 Nov 2026 — no demo key ships
       in this file. To change the preview host, add it to testHosts. */
    testHosts: ['nppf-exam-prep-preview.zolosmedia.workers.dev', 'localhost', '127.0.0.1'],
    testKeys: {
      'TEST-3MONTH-2027': '3-month',
      'TEST-6MONTH-2027': '6-month',
      'TEST-12MONTH-2027': '12-month'
    }
  };
  /* True only on the staging preview (or local dev). Test keys are refused
     everywhere else — above all on triple9careers.co.uk. */
  function isPreviewHost() {
    try {
      var h = (typeof window !== 'undefined' && window.location && window.location.hostname) || '';
      return GUMROAD.testHosts.indexOf(String(h).toLowerCase()) !== -1;
    } catch (e) { return false; }
  }
  /* Purchase date from a Gumroad verify response: purchase.created_at
     first, sale_timestamp as fallback. Both arrive as ISO strings; a
     numeric unix timestamp is also accepted defensively. Returns an ISO
     string or null. */
  function purchaseDateFromVerify(data) {
    var p = data && data.purchase;
    if (!p) return null;
    var raw = p.created_at || p.sale_timestamp || null;
    if (raw === null || raw === undefined || raw === '') return null;
    if (typeof raw === 'number') {
      var d = new Date(raw < 100000000000 ? raw * 1000 : raw);
      return isNaN(d.getTime()) ? null : d.toISOString();
    }
    var dd = new Date(String(raw));
    return isNaN(dd.getTime()) ? null : dd.toISOString();
  }
  function addMonths(d, n) {
    var x = new Date(d.getTime());
    var day = x.getDate();
    x.setMonth(x.getMonth() + n);
    if (x.getDate() < day) x.setDate(0); /* clamp month-end overflow */
    return x;
  }
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  function fmtDate(d) { d = new Date(d); return d.getDate() + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear(); }
  /* Expiry rules, enforced by this app (Gumroad keys for one-time products
     do not expire on their own). Every tier expires a fixed time after the
     PURCHASE date: 3 months (£19.99), 6 months (£27.99) or 12 months
     (£39.99). The anchor is lic.purchaseDate, read from the verify
     response's purchase.created_at (see purchaseDateFromVerify) — so
     expiry is exact and identical on every device the key is entered on.
     lic.activatedAt is only a fallback for stored licenses saved before
     the purchase date was recorded. Test keys: the "purchase date" is
     the day the test key was entered, so they expire tier-months from
     entry and are labelled TEST MODE everywhere. */
  function licenseExpiry(lic) {
    if (!lic) return null;
    var months = (GUMROAD.products[lic.plan] || {}).months;
    if (!months) return null;
    return addMonths(new Date(lic.purchaseDate || lic.activatedAt), months);
  }
  /* 'none' | 'active' | 'expired' | 'overused' (uses counter above the cap). */
  function licenseStatus(now) {
    var lic = state.license;
    if (!lic || typeof lic !== 'object' || !lic.key || !lic.plan) return 'none';
    now = now || new Date();
    var exp = licenseExpiry(lic);
    if (!exp || isNaN(exp.getTime()) || exp.getTime() <= now.getTime()) return 'expired';
    if (typeof lic.uses === 'number' && lic.uses > GUMROAD.maxUses) return 'overused';
    return 'active';
  }
  function licensePlanLabel(lic) {
    if (!lic) return '';
    if (lic.test) {
      var tp = GUMROAD.products[lic.plan];
      return 'TEST MODE — ' + (tp ? tp.label : lic.plan) + ' (no real purchase)';
    }
    var p = GUMROAD.products[lic.plan];
    return p ? p.label : lic.plan;
  }

  function nextNieSitting() {
    var now = new Date(); now.setHours(0, 0, 0, 0);
    for (var i = 0; i < NIE_EXAMS.length; i++) {
      if (NIE_EXAMS[i].exam.getTime() >= now.getTime()) return NIE_EXAMS[i];
    }
    return NIE_EXAMS[NIE_EXAMS.length - 1];
  }
  function mockQuestionsForRank(rank) { return rank === 'NIE' ? NIE_MOCK_QUESTIONS : MOCK_QUESTIONS; }
  function mockMinutesForRank(rank) { return rank === 'NIE' ? NIE_MOCK_MINUTES : MOCK_MINUTES; }
  /* ---------- mock setup (custom question count + time limit) ----------
     The full real-exam format stays the clearly-labelled default
     (Sergeant/Inspector 50 questions / 60 minutes; NIE 80 / 120). A buyer
     can pick a shorter run instead. The choice is remembered per rank. */
  var MOCK_SETUP_OPTIONS = {
    NPPF: { questions: [10, 25, 50], minutes: [15, 30, 60] },
    NIE: { questions: [10, 25, 50, 80], minutes: [15, 30, 60, 120] }
  };
  function mockSetupOptions(rank) { return rank === 'NIE' ? MOCK_SETUP_OPTIONS.NIE : MOCK_SETUP_OPTIONS.NPPF; }
  function fullMockSetup(rank) { return { questions: mockQuestionsForRank(rank), minutes: mockMinutesForRank(rank) }; }
  function mockSetupForRank(rank) {
    var stored = state.mockSetup && state.mockSetup[rank];
    var opts = mockSetupOptions(rank);
    if (stored && opts.questions.indexOf(stored.questions) !== -1 && opts.minutes.indexOf(stored.minutes) !== -1) {
      return { questions: stored.questions, minutes: stored.minutes };
    }
    return fullMockSetup(rank);
  }
  function isFullMockSetup(rank, setup) {
    var f = fullMockSetup(rank);
    return setup.questions === f.questions && setup.minutes === f.minutes;
  }
  function setMockSetup(next) {
    if (!state.mockSetup || typeof state.mockSetup !== 'object') state.mockSetup = {};
    state.mockSetup[state.rank] = { questions: next.questions, minutes: next.minutes };
    saveState();
    renderMockIntro();
  }

  /* Topics are derived from the loaded bank (the full bank's topic names
     differ from the sample bank's), with a fallback for before load. */
  var FALLBACK_TOPICS = ['Crime', 'Evidence & Procedure', 'General Police Duties', 'PACE', 'NDM', 'Inspector Authorisations'];
  function allTopics() {
    if (!bankLoaded || bank.length === 0) return FALLBACK_TOPICS.slice();
    var seen = {}, list = [];
    questionsForRank(state.rank).forEach(function (q) {
      if (q.topic && !seen[q.topic]) { seen[q.topic] = true; list.push(q.topic); }
    });
    return list.length ? list : FALLBACK_TOPICS.slice();
  }

  var state = loadState();
  var bank = [];          /* all valid questions from questions.json */
  var bankLoaded = false;

  /* ---------- state ---------- */
  function defaultState() {
    return { rank: 'Sergeant', freeUsed: 0, license: null, totalAnswered: 0, totalCorrect: 0, wrongIds: [], topicStats: {}, mockBest: null, byRank: {}, mockSetup: {} };
  }
  /* Per-rank progress (readiness dial, topic stats) so NIE progress does not
     mix with Sergeant/Inspector progress. byRank[rank] = {totalAnswered, totalCorrect, topicStats}. */
  function rankStats(rank) {
    if (!state.byRank || typeof state.byRank !== 'object') state.byRank = {};
    if (!state.byRank[rank]) state.byRank[rank] = { totalAnswered: 0, totalCorrect: 0, topicStats: {} };
    return state.byRank[rank];
  }
  function loadState() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaultState();
      var s = JSON.parse(raw);
      var d = defaultState();
      for (var k in d) if (s[k] !== undefined) d[k] = s[k];
      if (!Array.isArray(d.wrongIds)) d.wrongIds = [];
      if (d.license !== null && (typeof d.license !== 'object' || typeof d.license.key !== 'string' || typeof d.license.plan !== 'string')) d.license = null;
      if (typeof d.topicStats !== 'object' || d.topicStats === null) d.topicStats = {};
      if (typeof d.byRank !== 'object' || d.byRank === null) d.byRank = {};
      return d;
    } catch (e) { return defaultState(); }
  }
  function saveState() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) { /* storage full/blocked: app still works for this session */ }
  }
  function canAnswer() { return licenseStatus() === 'active' || state.freeUsed < FREE_LIMIT; }
  function freeRemaining() { return licenseStatus() === 'active' ? Infinity : Math.max(0, FREE_LIMIT - state.freeUsed); }
  /* Free-sample session size (2 Dec 2026): a free user gets at most
     their remaining free questions in any one quiz / mock / review
     session — the 5 free questions are a complete sample with full
     results, then the licence prompt. Paid users are unaffected. */
  function sessionLimit(n) { return Math.min(n, freeRemaining()); }
  /* Effective mock setup for this user: the chosen setup, capped to the
     free allowance for free users, with the time limit scaled in
     proportion (5-minute floor) so a 5-question sample still feels like
     a timed mock. Paid users get the setup exactly as chosen. */
  function effectiveMockSetup(setup) {
    var n = Math.min(setup.questions, freeRemaining());
    var minutes = licenseStatus() === 'active' ? setup.minutes : Math.max(5, Math.round(setup.minutes * n / setup.questions));
    return { questions: n, minutes: minutes };
  }

  /* ---------- helpers ---------- */
  function $(id) { return document.getElementById(id); }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function daysUntil(date) {
    var now = new Date(); now.setHours(0, 0, 0, 0);
    return Math.ceil((date.getTime() - now.getTime()) / 86400000);
  }
  function fmtDays(n) {
    if (n > 1) return n + ' days to go';
    if (n === 1) return '1 day to go';
    if (n === 0) return 'Today';
    return 'Exam under way';
  }

  /* ---------- question bank ---------- */
  function isValidQuestion(q) {
    return q && typeof q === 'object' &&
      typeof q.id === 'string' && q.id.length > 0 &&
      typeof q.question === 'string' && q.question.length > 0 &&
      Array.isArray(q.options) && q.options.length === 4 &&
      q.options.every(function (o) { return typeof o === 'string' && o.length > 0; }) &&
      Number.isInteger(q.answer) && q.answer >= 0 && q.answer < 4 &&
      typeof q.topic === 'string' && q.topic.length > 0;
  }
  function questionsForRank(rank) {
    /* Rank values in the bank are lowercase ('sergeant'/'inspector'/'both'/'nie');
       compare case-insensitively so either convention works. */
    if (rank === 'NIE') return bank.filter(function (q) {
      return String(q.rank || '').toLowerCase() === 'nie';
    });
    if (rank === 'Inspector') return bank.filter(function (q) {
      /* Inspector candidates need Sergeant-level material too — but never NIE questions */
      return String(q.rank || '').toLowerCase() !== 'nie';
    });
    return bank.filter(function (q) {
      var r = String(q.rank || '').toLowerCase();
      return r === 'sergeant' || r === 'both' || r === '';
    });
  }
  function questionsForTopic(topic) {
    return questionsForRank(state.rank).filter(function (q) { return q.topic === topic; });
  }
  /* Shuffle the four options for one attempt, keeping the correct answer tracked. */
  function prepareQuestion(q) {
    var opts = q.options.map(function (text, i) { return { text: text, correct: i === q.answer }; });
    return { q: q, options: shuffle(opts) };
  }
  function recordAnswer(q, correct) {
    state.totalAnswered += 1;
    if (correct) state.totalCorrect += 1;
    if (licenseStatus() !== 'active') state.freeUsed = Math.min(FREE_LIMIT, state.freeUsed + 1);
    var ts = state.topicStats[q.topic] || { correct: 0, total: 0 };
    ts.total += 1; if (correct) ts.correct += 1;
    state.topicStats[q.topic] = ts;
    /* Per-rank stats (see rankStats): dashboard readiness is per-rank. */
    var rs = rankStats(state.rank);
    rs.totalAnswered += 1; if (correct) rs.totalCorrect += 1;
    var rts = rs.topicStats[q.topic] || { correct: 0, total: 0 };
    rts.total += 1; if (correct) rts.correct += 1;
    rs.topicStats[q.topic] = rts;
    var idx = state.wrongIds.indexOf(q.id);
    if (correct) { if (idx !== -1) state.wrongIds.splice(idx, 1); }
    else if (idx === -1) { state.wrongIds.push(q.id); }
    saveState();
  }

  /* Fixed header shows the current rank + days to its next exam. */
  function updateHeader() {
    var hdrRank = $('header-rank');
    if (hdrRank) hdrRank.textContent = state.rank;
    var hdrCount = $('header-countdown');
    if (hdrCount) {
      if (state.rank === 'Inspector') hdrCount.textContent = fmtDays(daysUntil(INSPECTOR_EXAM)) + ' · Inspector';
      else if (state.rank === 'NIE') hdrCount.textContent = fmtDays(daysUntil(nextNieSitting().exam)) + ' · NIE';
      else hdrCount.textContent = fmtDays(daysUntil(SERGEANT_EXAM)) + ' · Sergeant';
    }
  }
  var VIEWS = ['dashboard', 'quiz', 'mock', 'review', 'pricing'];
  function showView(name) {
    VIEWS.forEach(function (v) {
      var el = $('view-' + v);
      if (el) el.hidden = (v !== name);
    });
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      if (a.getAttribute('data-nav') === name) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    var mainEl=document.getElementById('main'); window.scrollTo(0, mainEl?Math.max(0,mainEl.getBoundingClientRect().top+window.scrollY-8):0); /* audit-fix: land on the pane, not the site header */
    var activeEl = $('view-' + name);
    if (activeEl) activeEl.scrollTop = 0; /* app shell: reset the panel scroll, the page itself never scrolls */
    updateHeader();
    if (name === 'dashboard') renderDashboard();
    if (name === 'quiz') renderQuizPicker();
    if (name === 'mock') renderMockIntro();
    if (name === 'review') renderReviewIntro();
    if (name === 'pricing') renderPricing();
    try { history.replaceState(null, '', name === 'dashboard' ? location.pathname : '#' + name); } catch (e) {}
  }
  function viewFromHash() {
    var h = (location.hash || '').replace('#', '');
    return VIEWS.indexOf(h) >= 0 ? h : 'dashboard';
  }
  window.addEventListener('hashchange', function () { showView(viewFromHash()); });
  document.querySelectorAll('[data-nav]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      showView(a.getAttribute('data-nav'));
    });
  });

  /* ---------- dashboard ---------- */
  function renderDashboard() {
    updateHeader();
    /* Rank selector */
    $('rank-sergeant').setAttribute('aria-pressed', state.rank === 'Sergeant' ? 'true' : 'false');
    $('rank-inspector').setAttribute('aria-pressed', state.rank === 'Inspector' ? 'true' : 'false');
    $('rank-nie').setAttribute('aria-pressed', state.rank === 'NIE' ? 'true' : 'false');

    /* Countdowns */
    $('count-sergeant').textContent = fmtDays(daysUntil(SERGEANT_EXAM));
    $('count-inspector').textContent = fmtDays(daysUntil(INSPECTOR_EXAM));
    var nie = nextNieSitting();
    $('count-nie').textContent = fmtDays(daysUntil(nie.exam));
    $('reg-nie').textContent = 'Registration opens ' + nie.regOpens + ' — closes ' + nie.regCloses + '.';

    /* NIE-only facts strip + disclaimer, visible in NIE mode only */
    var isNie = state.rank === 'NIE';
    $('nie-facts').hidden = !isNie;
    $('nie-disclaimer').hidden = !isNie;

    /* Readiness dial: % correct for THIS rank only (per-rank stats) */
    var rs = rankStats(state.rank);
    var pct = rs.totalAnswered > 0 ? Math.round(100 * rs.totalCorrect / rs.totalAnswered) : 0;
    $('dial-pct').textContent = pct + '%';
    var circ = 351.86;
    $('dial-arc').setAttribute('stroke-dashoffset', String(circ * (1 - pct / 100)));
    $('dial-svg').setAttribute('aria-label', 'Readiness score: ' + pct + ' percent correct');
    $('answered-summary').textContent = rs.totalAnswered + ' question' + (rs.totalAnswered === 1 ? '' : 's') +
      ' answered, ' + rs.totalCorrect + ' correct.';
    $('readiness-text').textContent = rs.totalAnswered === 0
      ? 'Answer some questions to build your readiness score. It is based on the questions you have answered in this app, not on an official assessment.'
      : pct >= 80 ? 'Strong work — keep it up. Focus next on your weakest topics below.'
      : pct >= 60 ? 'On track against the 60% practice benchmark. Your weakest topics are below — work those next.'
      : 'Early days. Work through one topic at a time and review anything you get wrong.';

    /* Topic progress bars */
    var wrap = $('topic-progress');
    var html = '<h3 style="margin-top:22px">Progress by topic</h3>';
    var any = false;
    allTopics().forEach(function (topic) {
      var ts = rs.topicStats[topic];
      var total = ts ? ts.total : 0;
      var correct = ts ? ts.correct : 0;
      var p = total > 0 ? Math.round(100 * correct / total) : 0;
      if (total > 0) any = true;
      html += '<div class="topic-row"><div class="topic-head"><span>' + esc(topic) + '</span><span>' +
        (total > 0 ? correct + ' / ' + total + ' correct (' + p + '%)' : 'Not started yet') +
        '</span></div><div class="bar"><span style="width:' + p + '%"></span></div></div>';
    });
    if (!any) html += '<p class="muted" style="margin-top:8px">No topics started yet — pick a topic quiz below to begin.</p>';
    wrap.innerHTML = html;

    /* Free tier */
    var licActive = licenseStatus() === 'active';
    var used = licActive ? 0 : state.freeUsed;
    $('free-count').textContent = licActive
      ? 'Paid access — unlimited questions'
      : used + ' of ' + FREE_LIMIT + ' free questions used';
    var bar = $('free-bar');
    bar.setAttribute('aria-valuenow', String(used));
    bar.firstElementChild.style.width = (licActive ? 100 : Math.round(100 * used / FREE_LIMIT)) + '%';
    $('free-note').textContent = licActive
      ? 'You have paid access — unlimited questions.'
      : freeRemaining() === 0
        ? 'You have used all 5 free questions. Pay once to keep going.'
        : freeRemaining() + ' free question' + (freeRemaining() === 1 ? '' : 's') + ' left, then pay once to unlock everything.';
    renderLicenseStatus();

    /* Review count */
    $('review-count-btn').textContent = String(state.wrongIds.length);
  }
  $('rank-sergeant').addEventListener('click', function () { state.rank = 'Sergeant'; saveState(); renderDashboard(); });
  $('rank-inspector').addEventListener('click', function () { state.rank = 'Inspector'; saveState(); renderDashboard(); });
  $('rank-nie').addEventListener('click', function () { state.rank = 'NIE'; saveState(); renderDashboard(); });
  $('reset-progress').addEventListener('click', function () {
    if (window.confirm('Reset all progress on this device? This clears your free-question count, scores and review queue.')) {
      state = defaultState(); saveState(); renderDashboard();
    }
  });
  $('cta-quiz').addEventListener('click', function () { showView('quiz'); });
  $('cta-mock').addEventListener('click', function () { showView('mock'); });
  $('cta-review').addEventListener('click', function () { showView('review'); });

  /* ---------- paywall ---------- */
  function showPaywall() { $('paywall').hidden = false; }
  function hidePaywall() { $('paywall').hidden = true; }
  $('paywall-close').addEventListener('click', function () { hidePaywall(); showView('dashboard'); });
  /* Payment buttons are plain links to the Gumroad products
     (one per tier). No JS interception — clicking goes to Gumroad. */

  /* ---------- shared single-question player (quiz + review) ---------- */
  function renderOptions(container, prepared, onPick) {
    container.innerHTML = '';
    prepared.options.forEach(function (opt, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'option';
      b.textContent = String.fromCharCode(65 + i) + '. ' + opt.text;
      b.addEventListener('click', function () { onPick(i, b); });
      container.appendChild(b);
    });
  }
  function markOptions(container, prepared, pickedIdx) {
    Array.prototype.forEach.call(container.children, function (btn, i) {
      btn.disabled = true;
      if (prepared.options[i].correct) btn.classList.add('correct');
      else if (i === pickedIdx) btn.classList.add('wrong');
      else btn.classList.add('dim');
    });
  }
  function feedbackHtml(prepared, correct) {
    var q = prepared.q;
    return '<strong>' + (correct ? 'Correct' : 'Not quite — the answer is ' +
      esc(prepared.options.filter(function (o) { return o.correct; })[0].text)) + '</strong>' +
      '<p style="margin-top:8px">' + esc(q.explanation || 'No explanation was provided for this question.') + '</p>' +
      '<p class="source">Source: ' + esc(q.source || 'Triple 9 revision guides') + '</p>';
  }
  /* Full results review list: every question in the finished session with
     the user's answer, the correct answer (when they got it wrong or left
     it blank) and the explanation. This is what a free user sees for
     their 5 free questions — score, right/wrong, correct answers and
     explanations — before the licence prompt. */
  function resultsReviewHtml(items, pickedAt) {
    var html = '<h3>Your answers</h3><div class="results-review">';
    items.forEach(function (item, i) {
      var picked = pickedAt(item, i);
      var hasPick = picked !== null && picked !== undefined;
      var correctOpt = item.options.filter(function (o) { return o.correct; })[0];
      var isCorrect = hasPick && item.options[picked].correct;
      var cls = !hasPick ? 'unanswered' : (isCorrect ? 'correct' : 'wrong');
      html += '<div class="review-item ' + cls + '">' +
        '<p class="review-q"><strong>Q' + (i + 1) + '.</strong> ' + esc(item.q.question) + '</p>' +
        '<p class="review-a">Your answer: ' + (hasPick ? esc(item.options[picked].text) : 'Not answered') +
        ' <span class="review-mark">' + (!hasPick ? 'Not answered' : isCorrect ? '✓ Correct' : '✗ Wrong') + '</span></p>';
      if (!isCorrect) html += '<p class="review-correct">Correct answer: ' + esc(correctOpt.text) + '</p>';
      html += '<p class="review-exp">' + esc(item.q.explanation || 'No explanation was provided for this question.') + '</p>' +
        '<p class="source">Source: ' + esc(item.q.source || 'Triple 9 revision guides') + '</p></div>';
    });
    return html + '</div>';
  }

  /* ---------- topic quiz ---------- */
  var quiz = null; /* {topic, items:[prepared], idx, score, finished} */
  function renderQuizPicker() {
    var grid = $('topic-grid');
    grid.innerHTML = '';
    var perQuiz = sessionLimit(QUIZ_QUESTIONS);
    $('quiz-picker-eyebrow').textContent = licenseStatus() === 'active'
      ? 'Topic quiz · 10 questions'
      : 'Topic quiz · ' + perQuiz + ' free question' + (perQuiz === 1 ? '' : 's');
    $('quiz-picker-lede').textContent = licenseStatus() === 'active'
      ? 'Pick a topic and work through 10 questions, one at a time. You get instant feedback with an explanation and a source after each answer.'
      : canAnswer()
        ? 'Pick a topic and work through ' + perQuiz + ' question' + (perQuiz === 1 ? '' : 's') + ' with instant feedback. Your first 5 questions are free — then a licence code unlocks everything.'
        : 'You have used your 5 free questions. A licence code unlocks everything.';
    allTopics().forEach(function (topic) {
      var count = questionsForTopic(topic).length;
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'topic-btn';
      b.innerHTML = '<strong>' + esc(topic) + '</strong><span>' + count + ' question' + (count === 1 ? '' : 's') +
        ' available for ' + esc(state.rank) + ' &middot; ' + perQuiz + ' per quiz</span>';
      b.disabled = count === 0;
      b.addEventListener('click', function () { startQuiz(topic); });
      grid.appendChild(b);
    });
    $('quiz-bank-note').textContent = bankLoaded
      ? 'Question bank: ' + questionsForRank(state.rank).length + ' questions available for ' + state.rank + ' (' + bank.length + ' in total across all ranks).'
      : 'Question bank is still loading.';
    $('quiz-picker').hidden = false;
    $('quiz-player').hidden = true;
    $('quiz-results').hidden = true;
  }
  function startQuiz(topic) {
    if (!bankLoaded) { window.alert('Questions are still loading — please try again in a moment.'); return; }
    if (!canAnswer()) { showPaywall(); return; }
    var pool = shuffle(questionsForTopic(topic));
    if (pool.length === 0) { window.alert('No questions are available for ' + topic + ' at ' + state.rank + ' yet.'); return; }
    quiz = { topic: topic, items: pool.slice(0, sessionLimit(QUIZ_QUESTIONS)).map(prepareQuestion), idx: 0, score: 0 };
    $('quiz-picker').hidden = true;
    $('quiz-results').hidden = true;
    $('quiz-player').hidden = false;
    renderQuizQuestion();
  }
  function renderQuizQuestion() {
    var item = quiz.items[quiz.idx];
    $('quiz-progress-label').textContent = 'Question ' + (quiz.idx + 1) + ' of ' + quiz.items.length + ' — ' + quiz.topic;
    $('quiz-score-label').textContent = 'Score: ' + quiz.score;
    $('quiz-progress-bar').style.width = Math.round(100 * quiz.idx / quiz.items.length) + '%';
    $('quiz-question').textContent = item.q.question;
    var fb = $('quiz-feedback'); fb.hidden = true; fb.className = 'feedback';
    $('quiz-next').hidden = true;
    renderOptions($('quiz-options'), item, function (pickedIdx) {
      item.picked = pickedIdx;
      var correct = item.options[pickedIdx].correct;
      markOptions($('quiz-options'), item, pickedIdx);
      recordAnswer(item.q, correct);
      if (correct) quiz.score += 1;
      $('quiz-score-label').textContent = 'Score: ' + quiz.score;
      fb.innerHTML = feedbackHtml(item, correct);
      fb.classList.add(correct ? 'correct' : 'wrong');
      fb.hidden = false;
      var next = $('quiz-next');
      next.textContent = quiz.idx + 1 >= quiz.items.length ? 'See my results' : 'Next question';
      next.hidden = false;
      renderDashboardCountsOnly();
    });
  }
  $('quiz-next').addEventListener('click', function () {
    if (!canAnswer() && quiz.idx + 1 < quiz.items.length) { showPaywall(); return; }
    if (quiz.idx + 1 >= quiz.items.length) { finishQuiz(); return; }
    quiz.idx += 1;
    renderQuizQuestion();
  });
  $('quiz-quit').addEventListener('click', function () { finishQuiz(); });
  function finishQuiz() {
    $('quiz-player').hidden = true;
    $('quiz-results').hidden = false;
    $('quiz-results-score').textContent = quiz.score + ' / ' + quiz.items.length;
    var pct = quiz.items.length ? Math.round(100 * quiz.score / quiz.items.length) : 0;
    $('quiz-results-text').textContent = quiz.topic + ' — ' + pct + '% correct. ' +
      (pct >= 80 ? 'Excellent — this topic is in good shape.' : pct >= 60 ? 'Solid — above the 60% practice benchmark. Review the ones you missed.' : 'Keep working on this topic — review the ones you missed below.') +
      (!canAnswer() ? ' You have used your 5 free questions — a licence code unlocks everything.' : '');
    $('quiz-results-topics').innerHTML = resultsReviewHtml(quiz.items, function (item) { return item.picked; });
    $('quiz-unlock').hidden = canAnswer();
  }
  $('quiz-unlock').addEventListener('click', function () { showPaywall(); });
  $('quiz-again').addEventListener('click', function () { renderQuizPicker(); });
  $('quiz-to-review').addEventListener('click', function () { showView('review'); });
  $('quiz-to-dash').addEventListener('click', function () { showView('dashboard'); });

  /* ---------- mock exam ---------- */
  var mock = null; /* {items, idx, answers:[pickedIdx|null], flagged:Set, timerId, endsAt, setup:{questions,minutes}} */
  function renderMockIntro() {
    stopMockTimer();
    $('mock-intro').hidden = false;
    $('mock-player').hidden = true;
    $('mock-results').hidden = true;
    var n = questionsForRank(state.rank).length;
    var setup = mockSetupForRank(state.rank);
    var eff = effectiveMockSetup(setup);
    var full = isFullMockSetup(state.rank, eff);
    $('mock-eyebrow').textContent = 'Timed mock exam · ' + eff.questions + ' question' + (eff.questions === 1 ? '' : 's') + ' · ' + eff.minutes + ' minutes';
    if (state.rank === 'NIE') {
      $('mock-lede').textContent = full
        ? 'Eighty questions aligned to the Blackstone\u2019s Police Investigators\u2019 Manual 2027 syllabus (Parts 1\u20134), under a 120-minute countdown — the same length as the real NIE. Questions are drawn in the exam\u2019s proportions: Part 1 Powers and Procedures 34, Part 2 Serious Crime 22, Part 3 Property Offences 13, Part 4 Sexual Offences 11. Move between questions with Previous and Next, and flag any you want to come back to. Your answers are saved as you go. One full 80-question mock uses under half of the 173-question bank, so a second mock repeats few questions.'
        : eff.questions + (eff.questions === 1 ? ' question' : ' questions') + ' aligned to the Blackstone\u2019s Police Investigators\u2019 Manual 2027 syllabus (Parts 1\u20134), under a ' + eff.minutes + '-minute countdown — drawn in the exam\u2019s proportions where the bank allows. Move between questions with Previous and Next, and flag any you want to come back to. Your answers are saved as you go.';
    } else {
      $('mock-lede').textContent = full
        ? 'Fifty questions across all topics, under a 60-minute countdown. Move between questions with Previous and Next, and flag any you want to come back to. Your answers are saved as you go.'
        : eff.questions + (eff.questions === 1 ? ' question' : ' questions') + ' across all topics, under a ' + eff.minutes + '-minute countdown. Move between questions with Previous and Next, and flag any you want to come back to. Your answers are saved as you go.';
    }
    $('mock-bank-note').textContent = bankLoaded
      ? (n >= eff.questions
        ? eff.questions + ' questions will be drawn at random from ' + n + ' available for ' + state.rank + '.'
        : 'Only ' + n + ' questions are available for ' + state.rank + ' right now, so this mock uses all ' + n + '. The full question bank will provide the full ' + eff.questions + '.')
      : 'Question bank is still loading.';
    renderMockSetup();
    if (licenseStatus() !== 'active') $('mock-setup-note').textContent = 'Free sample — ' + eff.questions + (eff.questions === 1 ? ' question' : ' questions') + ' with full answers at the end. Pay once for full mock exams.';
  }
  function renderMockSetup() {
    var opts = mockSetupOptions(state.rank);
    var setup = mockSetupForRank(state.rank);
    var full = fullMockSetup(state.rank);
    var qWrap = $('mock-setup-questions');
    qWrap.innerHTML = '';
    opts.questions.forEach(function (n) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'setup-btn';
      b.setAttribute('aria-pressed', setup.questions === n ? 'true' : 'false');
      b.innerHTML = esc(String(n)) + ' questions' + (n === full.questions ? ' <small>Same as the real exam</small>' : '');
      b.addEventListener('click', function () { setMockSetup({ questions: n, minutes: setup.minutes }); });
      qWrap.appendChild(b);
    });
    var mWrap = $('mock-setup-minutes');
    mWrap.innerHTML = '';
    opts.minutes.forEach(function (m) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'setup-btn';
      b.setAttribute('aria-pressed', setup.minutes === m ? 'true' : 'false');
      b.innerHTML = esc(String(m)) + ' minutes' + (m === full.minutes ? ' <small>Same as the real exam</small>' : '');
      b.addEventListener('click', function () { setMockSetup({ questions: setup.questions, minutes: m }); });
      mWrap.appendChild(b);
    });
    $('mock-setup-note').textContent = isFullMockSetup(state.rank, setup)
      ? 'Full mock — the same format as the real exam.'
      : 'A shorter practice run — marked the same way as a full mock.';
  }
  /* NIE mock draw: mirror the real paper's proportions (34/22/13/11 of 80),
     scaled to the chosen count by largest remainder, so a shorter NIE mock
     still mirrors the exam. If the bank is ever short in a topic, top up
     from the rest of the pool — no repeats. */
  function drawMockPool(rank, count) {
    var pool = shuffle(questionsForRank(rank));
    if (rank !== 'NIE') return pool.slice(0, count);
    var topics = Object.keys(NIE_MOCK_TOPICS);
    var total = 0;
    topics.forEach(function (t) { total += NIE_MOCK_TOPICS[t]; });
    var want = {};
    var remainders = [];
    var assigned = 0;
    topics.forEach(function (topic) {
      var exact = NIE_MOCK_TOPICS[topic] * count / total;
      var f = Math.floor(exact);
      want[topic] = f;
      assigned += f;
      remainders.push({ topic: topic, frac: exact - f });
    });
    remainders.sort(function (a, b) { return b.frac - a.frac; });
    var i = 0;
    while (assigned < count && remainders.length) {
      want[remainders[i % remainders.length].topic] += 1;
      assigned += 1;
      i += 1;
    }
    var out = [];
    topics.forEach(function (topic) {
      var topicPool = pool.filter(function (q) { return q.topic === topic; });
      out = out.concat(topicPool.slice(0, want[topic]));
    });
    if (out.length < count) {
      var seen = {};
      out.forEach(function (q) { seen[q.id] = true; });
      pool.forEach(function (q) {
        if (out.length < count && !seen[q.id]) { seen[q.id] = true; out.push(q); }
      });
    }
    return shuffle(out);
  }
  function startMock() {
    if (!bankLoaded) { window.alert('Questions are still loading — please try again in a moment.'); return; }
    if (!canAnswer()) { showPaywall(); return; }
    var setup = mockSetupForRank(state.rank);
    var eff = effectiveMockSetup(setup);
    var pool = drawMockPool(state.rank, eff.questions);
    if (pool.length === 0) { window.alert('No questions are available for ' + state.rank + ' yet.'); return; }
    var items = pool.slice(0, eff.questions).map(prepareQuestion);
    mock = { items: items, idx: 0, answers: items.map(function () { return null; }), flagged: {}, endsAt: Date.now() + eff.minutes * 60 * 1000, setup: eff };
    $('mock-intro').hidden = true;
    $('mock-results').hidden = true;
    $('mock-player').hidden = false;
    renderMockQuestion();
    startMockTimer();
    /* Scroll-hint listener (bound once): when the answer list can slide,
       the "More answers below" pill shows until the user reaches the
       bottom of the list. */
    var mockOptionsEl = $('mock-options');
    if (mockOptionsEl && !mockOptionsEl.dataset.hintBound) {
      mockOptionsEl.dataset.hintBound = '1';
      mockOptionsEl.addEventListener('scroll', function () {
        var atBottom = mockOptionsEl.scrollTop + mockOptionsEl.clientHeight >= mockOptionsEl.scrollHeight - 2;
        mockOptionsEl.classList.toggle('is-scrollable', !atBottom && mockOptionsEl.scrollHeight > mockOptionsEl.clientHeight + 2);
      }, { passive: true });
    }
  }
  function startMockTimer() {
    stopMockTimer();
    var tick = function () {
      if (!mock) return;
      var left = Math.max(0, mock.endsAt - Date.now());
      /* Ceil to whole seconds: the display starts at the full chosen time
         (30:00, not 29:59) and only drops a second once a whole second
         has actually elapsed. */
      var totalSecs = Math.ceil(left / 1000);
      var mins = Math.floor(totalSecs / 60);
      var secs = totalSecs % 60;
      var el = $('mock-timer');
      el.textContent = String(mins).padStart(2, '0') + ':' + String(secs).padStart(2, '0');
      el.classList.toggle('low', left <= 5 * 60 * 1000);
      if (left <= 0) { window.alert('Time is up — your mock exam is being marked.'); finishMock(); }
    };
    tick();
    mock.timerId = window.setInterval(tick, 1000);
  }
  function stopMockTimer() { if (mock && mock.timerId) { window.clearInterval(mock.timerId); mock.timerId = null; } }
  /* One-screen auto-fit (Dec 2026 redesign): after every render, shrink the
     question/options a step at a time (CSS .fit-compact, then .fit-tight)
     until the answer list fits its space with no scroll. If it still
     overflows at the tightest step, the list alone is allowed to slide
     internally — question and bottom bar stay pinned and reachable.
     The player records which step it needed in data-fit for measurement. */
  function fitMockPlayer() {
    var player = $('mock-player');
    if (!player || player.hidden || !mock) return;
    var opts = $('mock-options');
    player.classList.remove('fit-compact', 'fit-tight');
    player.setAttribute('data-fit', 'normal');
    var steps = ['fit-compact', 'fit-tight'];
    for (var i = 0; i < steps.length; i++) {
      if (opts.scrollHeight <= opts.clientHeight + 2) break;
      player.classList.add(steps[i]);
      player.setAttribute('data-fit', steps[i]);
    }
    /* Scroll hint: when only the answers slide (a long question at the
       tightest fit), a small pill at the bottom of the list says there's
       more below. The scroll listener clears it at the bottom of the list. */
    opts.classList.toggle('is-scrollable', opts.scrollHeight > opts.clientHeight + 2);
  }
  window.addEventListener('resize', function () { if (mock && !$('mock-player').hidden) fitMockPlayer(); });
  function renderMockQuestion() {
    var item = mock.items[mock.idx];
    $('mock-progress-label').textContent = (mock.idx + 1) + ' / ' + mock.items.length;
    var answered = mock.answers.filter(function (a) { return a !== null; }).length;
    $('mock-progress-bar').style.width = Math.round(100 * answered / mock.items.length) + '%';
    $('mock-question').textContent = item.q.question;
    /* Flag is a small icon button beside the question (v2): its state is the
       .flagged class + aria-pressed; the "Flagged" chip in the meta row is
       the visible label. */
    var flagBtn = $('mock-flag');
    flagBtn.classList.toggle('flagged', !!mock.flagged[mock.idx]);
    flagBtn.setAttribute('aria-pressed', mock.flagged[mock.idx] ? 'true' : 'false');
    var flagChip = $('mock-flag-chip');
    if (flagChip) flagChip.hidden = !mock.flagged[mock.idx];
    var container = $('mock-options');
    container.innerHTML = '';
    item.options.forEach(function (opt, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'option';
      if (mock.answers[mock.idx] === i) b.classList.add('selected'); /* selected = highlighted */
      b.textContent = String.fromCharCode(65 + i) + '. ' + opt.text;
      b.addEventListener('click', function () {
        if (mock.answers[mock.idx] === null) { /* first answer to this question counts once */ }
        mock.answers[mock.idx] = i;
        renderMockQuestion();
      });
      container.appendChild(b);
    });
    fitMockPlayer();
  }
  $('mock-start').addEventListener('click', startMock);
  $('mock-prev').addEventListener('click', function () { if (mock.idx > 0) { mock.idx -= 1; renderMockQuestion(); } });
  $('mock-next').addEventListener('click', function () { if (mock.idx < mock.items.length - 1) { mock.idx += 1; renderMockQuestion(); } });
  $('mock-flag').addEventListener('click', function () {
    mock.flagged[mock.idx] = !mock.flagged[mock.idx];
    renderMockQuestion();
  });
  $('mock-finish').addEventListener('click', function () {
    var unanswered = mock.answers.filter(function (a) { return a === null; }).length;
    if (unanswered > 0 && !window.confirm(unanswered + ' question' + (unanswered === 1 ? ' is' : 's are') + ' still unanswered. Finish and mark the exam anyway?')) return;
    finishMock();
  });
  $('mock-quit').addEventListener('click', function () {
    if (window.confirm('Quit the mock exam without finishing? Your answers so far will not be marked.')) {
      stopMockTimer(); mock = null; renderMockIntro();
    }
  });
  /* v2 (Dec 2026): there is no navigator any more — no drawer, no grid, no
     jump. Navigation is Previous / Next only, so closeMockNav() and the
     Escape-to-close handler are deleted, not stubbed. */
  function finishMock() {
    if (!mock) return;
    stopMockTimer();
    var score = 0;
    var perTopic = {};
    mock.items.forEach(function (item, i) {
      var picked = mock.answers[i];
      var correct = picked !== null && item.options[picked].correct;
      if (picked !== null) recordAnswer(item.q, correct); /* unanswered questions do not count towards the free tier */
      if (correct) score += 1;
      var t = perTopic[item.q.topic] || { correct: 0, total: 0 };
      t.total += 1; if (correct) t.correct += 1;
      perTopic[item.q.topic] = t;
    });
    var total = mock.items.length;
    var pct = total ? score / total : 0;
    var finishedMock = mock; mock = null;
    $('mock-player').hidden = true;
    $('mock-results').hidden = false;
    $('mock-results-score').textContent = score + ' / ' + total + '  (' + Math.round(pct * 100) + '%)';
    var fs = (finishedMock && finishedMock.setup) || fullMockSetup(state.rank);
    var fsFull = isFullMockSetup(state.rank, fs);
    $('mock-results-setup').textContent = (fsFull ? 'Full mock — ' : 'Custom mock — ') + total + ' question' + (total === 1 ? '' : 's') + ', ' + fs.minutes + ' minute' + (fs.minutes === 1 ? '' : 's') + (fsFull ? ' (same as the real exam)' : '') + '.';
    var pill = $('mock-pass-pill');
    if (state.rank === 'NIE') {
      if (pct >= NIE_PASS_MARK) { pill.textContent = 'Above the NIE pass mark (55.7%)'; pill.className = 'pass-pill pass'; }
      else { pill.textContent = 'Below the NIE pass mark (55.7%)'; pill.className = 'pass-pill fail'; }
      $('mock-results-note').textContent = 'The real NIE pass mark is 55.7% — 39 correct out of 70 scored questions. The real paper has 80 questions but 10 are removed at marking, so it is scored out of 70; this mock is scored out of ' + total + ' and the percentage above is the closest comparison.';
    } else {
      if (pct >= PASS_BENCHMARK) { pill.textContent = 'Above the practice benchmark'; pill.className = 'pass-pill pass'; }
      else { pill.textContent = 'Below the practice benchmark'; pill.className = 'pass-pill fail'; }
      $('mock-results-note').textContent = 'The benchmark is 60%. This is a practice benchmark for this app only — it is not an official College of Policing pass mark.';
    }
    if (!canAnswer()) $('mock-results-note').textContent += ' You have used your 5 free questions — a licence code unlocks everything.';
    var html = '<h3>Breakdown by topic</h3>';
    Object.keys(perTopic).sort().forEach(function (topic) {
      var t = perTopic[topic];
      var p = t.total ? Math.round(100 * t.correct / t.total) : 0;
      html += '<div class="topic-row"><div class="topic-head"><span>' + esc(topic) + '</span><span>' + t.correct + ' / ' + t.total + ' (' + p + '%)</span></div><div class="bar"><span style="width:' + p + '%"></span></div></div>';
    });
    $('mock-results-topics').innerHTML = html;
    $('mock-results-review').innerHTML = resultsReviewHtml(finishedMock.items, function (item, i) { return finishedMock.answers[i]; });
    $('mock-unlock').hidden = canAnswer();
    if (state.mockBest === null || score > state.mockBest) { state.mockBest = score; saveState(); }
  }
  $('mock-unlock').addEventListener('click', function () { showPaywall(); });
  $('mock-again').addEventListener('click', function () { renderMockIntro(); });
  $('mock-to-review').addEventListener('click', function () { showView('review'); });
  $('mock-to-dash').addEventListener('click', function () { showView('dashboard'); });

  /* ---------- review (spaced repetition) ---------- */
  var review = null; /* {items:[prepared], idx, correctThisSession} */
  function dueQuestions() {
    /* Review queue scoped to the current rank: NIE wrong answers only show in NIE mode. */
    var pool = {};
    questionsForRank(state.rank).forEach(function (q) { pool[q.id] = q; });
    return state.wrongIds.map(function (id) { return pool[id]; }).filter(Boolean);
  }
  function renderReviewIntro() {
    $('review-intro').hidden = false;
    $('review-player').hidden = true;
    $('review-done').hidden = true;
    var due = dueQuestions();
    $('review-summary').textContent = due.length === 0
      ? 'Nothing is due for review right now. Questions you get wrong in a quiz or mock exam will appear here.'
      : due.length + ' question' + (due.length === 1 ? ' is' : 's are') + ' due for review.';
    $('review-start').disabled = due.length === 0;
    $('review-start').textContent = due.length === 0 ? 'Nothing due for review'
      : !canAnswer() ? 'Unlock to review'
      : 'Start review (' + sessionLimit(due.length) + ')';
  }
  function startReview() {
    if (!canAnswer()) { showPaywall(); return; }
    var due = shuffle(dueQuestions());
    if (due.length === 0) { window.alert('Nothing is due for review right now.'); return; }
    review = { items: due.slice(0, sessionLimit(due.length)).map(prepareQuestion), idx: 0, correctThisSession: 0 };
    $('review-intro').hidden = true;
    $('review-done').hidden = true;
    $('review-player').hidden = false;
    renderReviewQuestion();
  }
  function renderReviewQuestion() {
    var item = review.items[review.idx];
    $('review-progress-label').textContent = 'Review ' + (review.idx + 1) + ' of ' + review.items.length;
    $('review-score-label').textContent = 'Correct this session: ' + review.correctThisSession;
    $('review-progress-bar').style.width = Math.round(100 * review.idx / review.items.length) + '%';
    $('review-question').textContent = item.q.question;
    var fb = $('review-feedback'); fb.hidden = true; fb.className = 'feedback';
    $('review-next').hidden = true;
    renderOptions($('review-options'), item, function (pickedIdx) {
      var correct = item.options[pickedIdx].correct;
      markOptions($('review-options'), item, pickedIdx);
      recordAnswer(item.q, correct);
      if (correct) review.correctThisSession += 1;
      $('review-score-label').textContent = 'Correct this session: ' + review.correctThisSession;
      fb.innerHTML = feedbackHtml(item, correct);
      fb.classList.add(correct ? 'correct' : 'wrong');
      fb.hidden = false;
      $('review-next').textContent = review.idx + 1 >= review.items.length ? 'Finish review' : 'Next review question';
      $('review-next').hidden = false;
      renderDashboardCountsOnly();
    });
  }
  $('review-start').addEventListener('click', startReview);
  $('review-next').addEventListener('click', function () {
    if (!canAnswer() && review.idx + 1 < review.items.length) { showPaywall(); return; }
    if (review.idx + 1 >= review.items.length) { finishReview(); return; }
    review.idx += 1;
    renderReviewQuestion();
  });
  $('review-quit').addEventListener('click', finishReview);
  function finishReview() {
    if (!review) { renderReviewIntro(); return; }
    var done = review; review = null;
    $('review-player').hidden = true;
    $('review-done').hidden = false;
    $('review-done-text').textContent = 'You answered ' + done.correctThisSession + ' of ' + done.items.length +
      ' correctly this session. ' + dueQuestions().length + ' question' + (dueQuestions().length === 1 ? ' is' : 's are') +
      ' still due for review.' +
      (!canAnswer() ? ' You have used your 5 free questions — a licence code unlocks everything.' : '');
    $('review-unlock').hidden = canAnswer();
  }
  $('review-unlock').addEventListener('click', function () { showPaywall(); });
  $('review-again').addEventListener('click', function () { renderReviewIntro(); startReview(); });
  $('review-to-dash').addEventListener('click', function () { showView('dashboard'); });

  /* ---------- pricing ---------- */
  function renderPricing() {
    $('pricing-free-count').textContent = licenseStatus() === 'active'
      ? 'You have paid access — unlimited questions.'
      : 'You have used ' + state.freeUsed + ' of ' + FREE_LIMIT + ' free questions' +
        (freeRemaining() > 0 ? ' — ' + freeRemaining() + ' free left.' : ' — no free questions left.');
  }
  /* Keep the dashboard free counter fresh after answers without a full re-render. */
  function renderDashboardCountsOnly() { /* dashboard re-renders fully when next visited */ }

  /* ---------- Gumroad license verification ---------- */
  /* One verify call. Returns a promise of {ok, status, data} where data is
     Gumroad's JSON ({success, uses, purchase, message}). Network failure
     rejects — callers must treat that as "unknown", never as "invalid". */
  function verifyWithGumroad(productId, key, increment) {
    var url = GUMROAD.verifyUrl || GUMROAD.verifyDirect;
    var body = 'product_id=' + encodeURIComponent(productId) +
      '&license_key=' + encodeURIComponent(key) +
      '&increment_uses_count=' + (increment ? 'true' : 'false');
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: body
    }).then(function (res) {
      return res.json().then(function (data) {
        return { ok: res.ok, status: res.status, data: data || {} };
      });
    });
  }
  /* Gumroad keeps answering success for a refunded purchase, so a key is
     only good if the purchase itself is clean. */
  function purchaseIsCleanStrict(data) {
    var p = data && data.purchase;
    if (!p) return false;
    if (p.refunded || p.chargebacked || p.disputed) return false;
    if (p.dispute_won === false && p.disputed) return false;
    return true;
  }
  function setLicenseMsg(el, text, ok) {
    if (!el) return;
    el.textContent = text;
    el.className = 'license-msg' + (ok ? ' ok' : ' err');
  }
  /* Activate a pasted key: probe both products WITHOUT incrementing, then
     count exactly one use on the matching product. Returns a promise. */
  function activateLicense(rawKey, msgEl) {
    var key = String(rawKey || '').trim().toUpperCase();
    if (!key) { setLicenseMsg(msgEl, 'Enter the license key from your Gumroad email first.', false); return Promise.resolve(false); }
    /* TEST KEY MODE (preview only, see README). Checked BEFORE any
       network call: TEST- keys are validated locally and NEVER sent to
       Gumroad. They only work on the staging preview host — on any other
       host (including triple9careers.co.uk) they are rejected. */
    if (key.indexOf('TEST-') === 0) {
      if (!isPreviewHost()) {
        setLicenseMsg(msgEl, 'Test keys only work on the staging preview — they never work on the live site. Buy access on Gumroad for a real key.', false);
        return Promise.resolve(false);
      }
      var testPlan = GUMROAD.testKeys[key];
      if (!testPlan) {
        setLicenseMsg(msgEl, 'That test key is not recognised. The preview test keys are TEST-3MONTH-2027, TEST-6MONTH-2027 and TEST-12MONTH-2027.', false);
        return Promise.resolve(false);
      }
      var testNow = new Date();
      state.license = { key: key, plan: testPlan, productId: 'test', test: true,
        activatedAt: testNow.toISOString(), lastVerifiedAt: testNow.toISOString(),
        purchaseDate: testNow.toISOString(), uses: 0 };
      saveState();
      setLicenseMsg(msgEl, 'TEST MODE — unlocked ' + licensePlanLabel(state.license) + ', valid until ' + fmtDate(licenseExpiry(state.license)) + '. No real purchase was made.', true);
      hidePaywall(); renderDashboard();
      return Promise.resolve(true);
    }
    setLicenseMsg(msgEl, 'Checking your key with Gumroad…', true);
    var plans = ['12-month', '6-month', '3-month'];
    /* Three outcomes are told apart so the buyer gets an honest message:
       netFailed = Gumroad could not be reached at all (retry, do NOT say
       the key is wrong); overused = Gumroad accepted the key but its uses
       counter is over the cap; otherwise an unknown/refunded key. */
    var netFailed = false;
    var overused = false;
    var chain = Promise.resolve(null);
    plans.forEach(function (plan) {
      chain = chain.then(function (found) {
        if (found) return found;
        var pid = GUMROAD.products[plan].productId;
        return verifyWithGumroad(pid, key, false).then(function (r) {
          if (r.data && r.data.success === true && purchaseIsCleanStrict(r.data)) {
            if (typeof r.data.uses === 'number' && r.data.uses > GUMROAD.maxUses) {
              overused = true;
              return null;
            }
            return { plan: plan, productId: pid, probe: r.data };
          }
          return null;
        }).catch(function () { netFailed = true; return null; });
      });
    });
    return chain.then(function (found) {
      if (!found) {
        if (overused) {
          setLicenseMsg(msgEl, 'This key has been used on too many devices (over the 10-device limit). Contact Triple 9 Careers if you think this is a mistake.', false);
        } else if (netFailed) {
          setLicenseMsg(msgEl, 'Could not reach Gumroad — check your connection and try again. Your key has not been rejected; it just could not be checked yet.', false);
        } else {
          setLicenseMsg(msgEl, 'That key was not recognised for any of the three tiers. Check it matches your Gumroad email exactly, or contact Triple 9 Careers.', false);
        }
        return false;
      }
      /* Count one use for this activation (new device / reinstall). */
      return verifyWithGumroad(found.productId, key, true).then(function (r) {
        var now = new Date();
        /* Purchase date comes straight from Gumroad's verify response
           (purchase.created_at / sale_timestamp) — see
           purchaseDateFromVerify. Never from the activation date. */
        var pd = purchaseDateFromVerify(r.data) || purchaseDateFromVerify(found.probe);
        var lic = { key: key, plan: found.plan, productId: found.productId, test: false,
          activatedAt: now.toISOString(), lastVerifiedAt: now.toISOString(),
          uses: (r.data && typeof r.data.uses === 'number') ? r.data.uses : found.probe.uses,
          purchaseDate: pd };
        state.license = lic;
        saveState();
        var exp = licenseExpiry(lic);
        setLicenseMsg(msgEl, 'Unlocked — ' + licensePlanLabel(lic) + ', valid until ' + fmtDate(exp) + '.', true);
        hidePaywall(); renderDashboard();
        return true;
      }).catch(function () {
        /* The probe already proved the key good; the increment call failing
           must not block activation — record it without the counted use. */
        var now2 = new Date();
        var lic2 = { key: key, plan: found.plan, productId: found.productId, test: false,
          activatedAt: now2.toISOString(), lastVerifiedAt: now2.toISOString(),
          uses: found.probe.uses, purchaseDate: purchaseDateFromVerify(found.probe) };
        state.license = lic2;
        saveState();
        setLicenseMsg(msgEl, 'Unlocked — ' + licensePlanLabel(lic2) + ', valid until ' + fmtDate(licenseExpiry(lic2)) + '. (Gumroad could not be reached to count this use — it will be counted the next time the app checks with Gumroad.)', true);
        hidePaywall(); renderDashboard();
        return true;
      });
    }).catch(function () {
      setLicenseMsg(msgEl, 'Could not reach Gumroad — check your connection and try again. Your free questions are unaffected.', false);
      return false;
    });
  }
  /* Cache-first re-check of the stored key (increment=false, so it never
     burns the uses counter). Runs once on load. Policy (29 Nov 2026):
     a genuine in-date key is accepted EVERY time without fail — after the
     first successful verification the cached key, tier and expiry are
     trusted and Gumroad is NOT contacted on every visit, so the app works
     fully offline. Gumroad is only re-contacted when the stored expiry is
     within GUMROAD.reverifyWithinDays days (approaching) or has passed,
     to confirm the purchase is still clean and to refresh the purchase
     date. A network failure during that re-check NEVER locks the buyer
     out — the cached key stays as it is. Only a definitive negative
     answer from Gumroad itself (unknown key, refunded, disputed) clears
     the stored key. */
  function reverifyStoredLicense() {
    var lic = state.license;
    /* Test keys never touch Gumroad — they are checked locally on entry
       and expiry is enforced from their stored purchase date. */
    if (!lic || lic.test || !lic.productId || lic.productId === 'test') return;
    var exp = licenseExpiry(lic);
    if (!exp || isNaN(exp.getTime())) return;
    var daysLeft = (exp.getTime() - Date.now()) / 86400000;
    if (daysLeft > GUMROAD.reverifyWithinDays) return; /* in date with time to spare: cached and trusted, no Gumroad call */
    verifyWithGumroad(lic.productId, lic.key, false).then(function (r) {
      if (r.data && r.data.success === true && purchaseIsCleanStrict(r.data)) {
        lic.lastVerifiedAt = new Date().toISOString();
        if (typeof r.data.uses === 'number') lic.uses = r.data.uses;
        /* Re-read the purchase date from Gumroad, so expiry stays
           anchored to the real purchase even if the key is re-entered
           on a new device — and so a stored date that was wrong gets
           corrected instead of locking the buyer out. */
        var pd = purchaseDateFromVerify(r.data);
        if (pd) lic.purchaseDate = pd;
        saveState();
        renderDashboard();
      } else {
        /* Definitive negative from Gumroad (unknown / refunded /
           disputed key): the key is no longer good — clear it. */
        state.license = null; saveState(); renderDashboard();
      }
    }).catch(function () {
      /* Gumroad unreachable during a re-check: NEVER lock a previously
         verified buyer out. The cached key, tier and expiry are left
         exactly as they are; the app keeps working offline. */
    });
  }
  function renderLicenseStatus() {
    var box = $('license-status');
    if (!box) return;
    var lic = state.license;
    var st = licenseStatus();
    if (!lic || st === 'none') { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    if (st === 'active') {
      box.className = 'license-status' + (lic.test ? ' test' : '');
      box.innerHTML = '<strong>' + esc(licensePlanLabel(lic)) + ' — unlocked.</strong>' +
        (lic.test ? ' <strong>TEST MODE — preview testing only, no real purchase.</strong>' : '') +
        '<br>Valid until ' + esc(fmtDate(licenseExpiry(lic))) + '.' +
        (lic.plan === '12-month' ? '<br><strong>Your free revision guide:</strong> the 51-page Triple 9 guide (worth £7.99) is included with 12-month access.<br><button type="button" class="btn btn-primary" id="guide-download-btn" style="width:auto;min-height:44px;padding:8px 16px">Download the revision guide (PDF)</button>' : '') +
        '<br><button type="button" class="btn btn-ghost" id="license-remove-btn" style="width:auto;min-height:44px;padding:8px 16px">Remove my license key from this device</button>';
    } else if (st === 'expired') {
      box.className = 'license-status expired';
      box.innerHTML = '<strong>Your ' + esc(licensePlanLabel(lic)) + ' expired on ' + esc(fmtDate(licenseExpiry(lic))) + '.</strong><br>Buy again to unlock everything.' +
        '<br><button type="button" class="btn btn-ghost" id="license-remove-btn" style="width:auto;min-height:44px;padding:8px 16px">Remove my license key from this device</button>';
    } else { /* overused */
      box.className = 'license-status expired';
      box.innerHTML = '<strong>This key has been used on too many devices.</strong><br>Contact Triple 9 Careers if you think this is a mistake.' +
        '<br><button type="button" class="btn btn-ghost" id="license-remove-btn" style="width:auto;min-height:44px;padding:8px 16px">Remove my license key from this device</button>';
    }
    var gd = $('guide-download-btn');
    if (gd) gd.addEventListener('click', function () {
      gd.disabled = true; gd.textContent = 'Preparing your guide…';
      var sc = document.createElement('script'); sc.src = 'guide-pdf.js';
      sc.onload = function () {
        try {
          var bin = atob(window.T9_GUIDE_B64), bytes = new Uint8Array(bin.length);
          for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          var url = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
          var a = document.createElement('a'); a.href = url; a.download = 'triple9-revision-guide.pdf';
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
          gd.textContent = 'Download the revision guide (PDF)';
        } catch (e) { gd.textContent = 'Download failed — try again'; }
        gd.disabled = false;
      };
      sc.onerror = function () { gd.disabled = false; gd.textContent = 'Download failed — try again'; };
      document.body.appendChild(sc);
    });
    var rm = $('license-remove-btn');
    if (rm) rm.addEventListener('click', function () {
      state.license = null; saveState(); renderDashboard();
    });
  }
  $('license-verify-btn').addEventListener('click', function () {
    activateLicense($('license-key-input').value, $('license-message'));
  });
  $('license-key-input').addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); activateLicense($('license-key-input').value, $('license-message')); }
  });
  $('paywall-license-verify-btn').addEventListener('click', function () {
    activateLicense($('paywall-license-key-input').value, $('paywall-license-message'));
  });
  $('paywall-license-key-input').addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); activateLicense($('paywall-license-key-input').value, $('paywall-license-message')); }
  });
  /* Dashboard key box — the key is entered on the Triple 9 site itself,
     in this app. Same verification as the pricing/paywall boxes. */
  $('dash-license-verify-btn').addEventListener('click', function () {
    activateLicense($('dash-license-key-input').value, $('dash-license-message'));
  });
  $('dash-license-key-input').addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); activateLicense($('dash-license-key-input').value, $('dash-license-message')); }
  });

  /* ---------- load ---------- */
  /* TEST MODE notes (in the three key-entry boxes) are only shown on the
     staging preview host — never on the live site. */
  function showTestModeNotes() {
    var show = isPreviewHost();
    ['dash-test-note', 'pricing-test-note', 'paywall-test-note'].forEach(function (id) {
      var el = $(id);
      if (el) el.hidden = !show;
    });
  }
  /* Load the question bank AFTER first paint, when the browser is idle —
     questions.json is 1.1 MB (1,077 questions) and must never block the
     first render. requestIdleCallback with a 3 s timeout; setTimeout(0)
     fallback (also what the Node harness uses — it has no
     requestIdleCallback). The fetch uses the browser HTTP cache (the
     deploy sends Cache-Control: max-age=3600), so repeat visits do not
     re-download the bank; a bank update reaches users within the hour.
     Quiz/mock/review still refuse to start until bankLoaded, with the
     "still loading" alert — see startQuiz/startMock. */
  function loadBank() {
    fetch('questions.json')
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (data) {
        var list = Array.isArray(data) ? data : data.questions;
        if (!Array.isArray(list)) throw new Error('questions.json is not an array');
        bank = list.filter(isValidQuestion);
        bankLoaded = true;
        if (bank.length === 0) throw new Error('no valid questions');
        $('load-error').hidden = true;
        renderDashboard();
      })
      .catch(function () {
        bankLoaded = false;
        bank = [];
        $('load-error').hidden = false;
      });
  }
  function loadBankSoon() {
    if (typeof requestIdleCallback === 'function') {
      try { requestIdleCallback(loadBank, { timeout: 3000 }); return; } catch (e) { /* fall through */ }
    }
    setTimeout(loadBank, 0);
  }
  function init() {
    showTestModeNotes();
    showView(viewFromHash());
    loadBankSoon();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
  reverifyStoredLicense();
})();
