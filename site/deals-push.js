/* Blue Light Deals push opt-in — soft prompt, no nagging.
   Shows: (a) a permanent bell button in the deals toolbar, (b) one soft card
   after engagement (25s or 50% scroll), snoozed 14 days if dismissed.
   iPhone Safari (not home-screen): shows Add-to-Home-Screen guidance instead. */
(function () {
  var WORKER = 'https://triple9-deals-push.zolosmedia.workers.dev';
  var SNOOZE_KEY = 'bld-push-snooze', DONE_KEY = 'bld-push-on';
  var isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  var standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  var supported = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;

  function b64uToBytes(s) {
    var pad = '='.repeat((4 - s.length % 4) % 4);
    return Uint8Array.from(atob((s + pad).replace(/-/g, '+').replace(/_/g, '/')), function (c) { return c.charCodeAt(0); });
  }

  function card(html) {
    var el = document.createElement('div');
    el.id = 'bldPushCard';
    el.setAttribute('role', 'dialog');
    el.innerHTML = html;
    el.style.cssText = 'position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;max-width:520px;margin:0 auto;' +
      'background:#061A3A;color:#fff;border-radius:18px;padding:18px;box-shadow:0 18px 44px rgba(6,26,58,.5);' +
      'font-family:Barlow,system-ui,sans-serif;border:2px solid #38BDF8';
    document.body.appendChild(el);
    return el;
  }
  function dismiss(el, snooze) {
    if (snooze) localStorage.setItem(SNOOZE_KEY, String(Date.now() + 14 * 864e5));
    el.remove();
  }

  function showIOSHelp() {
    var el = card(
      '<div style="font-weight:800;font-size:19px;margin-bottom:6px;text-align:center">🔔 Deal alerts on your iPhone</div>' +
      '<p style="margin:0 0 12px;line-height:1.45;color:#D9E6F7">Apple only allows alerts for sites saved to your Home Screen. ' +
      'Tap <b>Share</b> (the square with the arrow), then <b>Add to Home Screen</b>, open the site from there and tap Turn on phone alerts. Takes 20 seconds.</p>' +
      '<button id="bldPushClose" style="background:#38BDF8;color:#061A3A;border:0;border-radius:999px;padding:11px 20px;font-weight:800;font-size:15px;cursor:pointer;width:100%">Got it</button>');
    el.querySelector('#bldPushClose').onclick = function () { dismiss(el, true); };
  }

  function showPrompt() {
    if (document.getElementById('bldPushCard')) return;
    if (isIOS && !standalone) return showIOSHelp();
    if (!supported || Notification.permission === 'denied') return;
    var el = card(
      '<div style="font-weight:800;font-size:19px;margin-bottom:6px;text-align:center">🔔 Get deal alerts on your phone</div>' +
      '<p style="margin:0 0 14px;line-height:1.45;color:#D9E6F7;text-align:center">We ping your phone at 10am and 7pm when new deals land. ' +
      'No spam, turn it off any time. No email, no account.</p>' +
      '<div style="display:flex;gap:10px">' +
      '<button id="bldPushYes" style="flex:1;background:#38BDF8;color:#061A3A;border:0;border-radius:999px;padding:12px;font-weight:800;font-size:15px;cursor:pointer">Turn on phone alerts</button>' +
      '<button id="bldPushNo" style="background:transparent;color:#D9E6F7;border:2px solid #3D5A85;border-radius:999px;padding:12px 18px;font-weight:700;font-size:15px;cursor:pointer">Not now</button></div>');
    el.querySelector('#bldPushNo').onclick = function () { dismiss(el, true); };
    el.querySelector('#bldPushYes').onclick = function () { subscribe(el); };
  }

  function subscribe(el) {
    Notification.requestPermission().then(function (perm) {
      if (perm !== 'granted') { dismiss(el, true); return; }
      return navigator.serviceWorker.register('/sw.js')
        .then(function () { return navigator.serviceWorker.ready; })
        .then(function (reg) {
          return fetch(WORKER + '/vapid-public-key').then(function (r) { return r.json(); })
            .then(function (d) {
              return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64uToBytes(d.key) });
            });
        })
        .then(function (sub) {
          return fetch(WORKER + '/subscribe', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(sub) });
        })
        .then(function () {
          localStorage.setItem(DONE_KEY, '1');
          el.innerHTML = '<div style="font-weight:800;font-size:18px">✅ You’re in!</div>' +
            '<p style="margin:6px 0 0;color:#D9E6F7;line-height:1.45">First ping lands on your phone at the next drop, 10am or 7pm.</p>';
          setTimeout(function () { dismiss(el, false); }, 3500);
          updateBell(); updateInline();
        });
    }).catch(function () { dismiss(el, true); });
  }

  /* Permanent bell in the deals toolbar (next to Saved / Codes / Join free). */
  function updateBell() {
    var bell = document.getElementById('bldPushBell');
    if (!bell) return;
    var on = localStorage.getItem(DONE_KEY) === '1' && supported && Notification.permission === 'granted';
    bell.innerHTML = on ? '🔔 Phone alerts on' : '🔔 Get phone alerts';
  }
  function addBell() {
    var bar = document.querySelector('.deals-toolbar');
    if (!bar || document.getElementById('bldPushBell')) return;
    var bell = document.createElement('button');
    bell.id = 'bldPushBell'; bell.type = 'button';
    bell.style.cssText = 'background:#38BDF8;color:#061A3A;border:0;border-radius:999px;padding:9px 16px;font-weight:800;font-size:14px;cursor:pointer;font-family:Barlow,system-ui,sans-serif';
    bell.onclick = showPrompt;
    bar.appendChild(bell);
    updateBell();
  }

  /* Inline opt-in card (homepage). Delegated so it survives the homepage
     re-render; label reflects current state. */
  function updateInline() {
    var on = localStorage.getItem(DONE_KEY) === '1' && supported && Notification.permission === 'granted';
    document.querySelectorAll('.bld-push-inline-btn').forEach(function (b) {
      b.textContent = on ? '🔔 Phone alerts are on' : '🔔 Turn on phone alerts';
    });
  }
  document.addEventListener('click', function (e) {
    if (e.target && e.target.closest && e.target.closest('.bld-push-inline-btn')) showPrompt();
  });

  document.addEventListener('DOMContentLoaded', function () {
    addBell();
    updateInline();
    /* Soft prompt only on the deals page — homepage card is opt-in only. */
    if (!/^\/deals(\/|$)/.test(location.pathname)) return;
    if (localStorage.getItem(DONE_KEY) === '1') return;
    if (Date.now() < parseInt(localStorage.getItem(SNOOZE_KEY) || '0', 10)) return;
    var shown = false;
    function maybe() { if (!shown) { shown = true; showPrompt(); } }
    setTimeout(maybe, 25000);
    window.addEventListener('scroll', function onScroll() {
      var h = document.documentElement;
      if (h.scrollTop / (h.scrollHeight - h.clientHeight) > 0.5) { window.removeEventListener('scroll', onScroll); maybe(); }
    }, { passive: true });
  });
})();
