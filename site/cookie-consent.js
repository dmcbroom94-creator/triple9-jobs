/* Triple 9 Careers — cookie consent (slim bar, 30 Dec 2026).
   Choice is stored for one year in localStorage and a first-party cookie.
   Google Analytics (G-HTPQTZXX7S) loads ONLY after "Accept all".
   "Essential only" never loads Analytics and clears any GA cookies.
   A "Cookies" link is added to the footer so people can change their mind. */
(function () {
  'use strict';
  if (window.__t9Consent) return;
  window.__t9Consent = true;

  var GA_ID = 'G-HTPQTZXX7S';
  var KEY = 't9_cookie_choice';
  var YEAR = 31536000; // 365 days, seconds

  function getChoice() {
    try { var v = localStorage.getItem(KEY); if (v) return v; } catch (e) {}
    var m = document.cookie.match(new RegExp('(?:^|; )' + KEY + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : null;
  }
  function setChoice(v) {
    try { localStorage.setItem(KEY, v); } catch (e) {}
    document.cookie = KEY + '=' + encodeURIComponent(v) + '; path=/; max-age=' + YEAR + '; SameSite=Lax';
  }
  function clearChoice() {
    try { localStorage.removeItem(KEY); } catch (e) {}
    document.cookie = KEY + '=; path=/; max-age=0; SameSite=Lax';
  }

  var gaLoaded = false;
  function loadGA() {
    if (gaLoaded) return;
    gaLoaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'update', { analytics_storage: 'granted' });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    window.gtag('js', new Date());
    window.gtag('config', GA_ID);
  }
  function denyGA() {
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    try { window.gtag('consent', 'update', { analytics_storage: 'denied' }); } catch (e) {}
    // Clear GA cookies on this host and its parent domain.
    var names = [];
    document.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (/^_ga($|_)/.test(n) || n === '_gid' || n === '_gat') names.push(n);
    });
    names.forEach(function (n) {
      document.cookie = n + '=; path=/; max-age=0';
      document.cookie = n + '=; path=/; max-age=0; domain=' + location.hostname;
      document.cookie = n + '=; path=/; max-age=0; domain=.' + location.hostname;
    });
  }

  var CSS =
    '.t9cb{position:fixed;left:0;right:0;bottom:0;z-index:99999;background:linear-gradient(180deg,#0A1F44,#020F26);' +
    'color:#fff;font-family:Inter,Arial,sans-serif;box-shadow:0 -8px 30px rgba(2,15,38,.45);border-top:2px solid #C9A227;padding:10px 0}' +
    '.t9cb .in{max-width:1180px;margin:0 auto;padding:0 22px;display:flex;align-items:center;gap:20px}' +
    '.t9cb h2{font-family:"Barlow Condensed",Inter,sans-serif;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#F2C94C;margin:0;font-size:19px;line-height:1.1;white-space:nowrap}' +
    '.t9cb p{margin:0;color:#E8EDF7;font-size:13px;line-height:1.4;max-width:640px}' +
    '.t9cb .txt{display:flex;align-items:center;gap:20px;flex:1}' +
    '.t9cb .btns{display:flex;gap:10px;flex-shrink:0;flex-wrap:wrap}' +
    '.t9cb button{font-family:Inter,Arial,sans-serif;font-weight:700;font-size:13.5px;border-radius:999px;padding:8px 18px;cursor:pointer;border:2px solid transparent}' +
    '.t9cb .accept{background:linear-gradient(180deg,#F2C94C,#D9A62E);color:#020F26;border-color:#F2C94C}' +
    '.t9cb .essential{background:transparent;color:#fff;border-color:rgba(255,255,255,.55)}' +
    '@media(max-width:700px){.t9cb .in{flex-wrap:wrap;gap:8px 14px}.t9cb .btns{width:100%}.t9cb .btns button{flex:1}}';

  var banner = null;
  function hideBanner() { if (banner) { banner.remove(); banner = null; } }
  function showBanner() {
    if (banner) return;
    if (!document.getElementById('t9cb-style')) {
      var st = document.createElement('style');
      st.id = 't9cb-style';
      st.textContent = CSS;
      document.head.appendChild(st);
    }
    banner = document.createElement('div');
    banner.className = 't9cb';
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-label', 'Cookie choices');
    banner.innerHTML =
      '<div class="in"><div class="txt"><h2>We use cookies</h2>' +
      '<p>We use essential cookies to make the site work, and analytics cookies to see which pages help people most. You can accept analytics or stick to essential only.</p></div>' +
      '<div class="btns"><button type="button" class="accept">Accept all</button>' +
      '<button type="button" class="essential">Essential only</button></div></div>';
    banner.querySelector('.accept').addEventListener('click', function () { setChoice('all'); loadGA(); hideBanner(); });
    banner.querySelector('.essential').addEventListener('click', function () { setChoice('essential'); denyGA(); hideBanner(); });
    document.body.appendChild(banner);
  }
  window.t9CookieSettings = function () { showBanner(); };
  // Delegated handler: works for the footer "Cookies" link printed in page
  // HTML and for links added later, even if a page re-renders its footer.
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('[data-t9-cookie-settings]') : null;
    if (a) { ev.preventDefault(); showBanner(); }
  });

  function addFooterLink() {
    if (document.querySelector('[data-t9-cookie-settings]')) return true;
    var nav = document.querySelector('footer nav') || document.querySelector('.t9-foot nav') || document.querySelector('footer');
    if (!nav) return false;
    var a = document.createElement('a');
    a.href = '#';
    a.textContent = 'Cookies';
    a.setAttribute('data-t9-cookie-settings', '');
    // Match a sibling footer link's inline style where the footer uses one.
    var sib = nav.querySelector('a');
    if (sib && sib.getAttribute('style')) a.setAttribute('style', sib.getAttribute('style'));
    a.addEventListener('click', function (ev) { ev.preventDefault(); showBanner(); });
    nav.appendChild(a);
    return true;
  }
  // Some pages render their footer after this script runs; keep trying
  // briefly until the footer appears, then add the link once.
  function ensureFooterLink() {
    if (addFooterLink()) return;
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      if (addFooterLink() || tries >= 20) clearInterval(iv);
    }, 500);
  }

  function init() {
    ensureFooterLink();
    var choice = getChoice();
    if (choice === 'all') {
      // Pages where the GA tag is still printed in the HTML already have it
      // running; do not load a second copy there.
      if (!document.querySelector('script[src*="googletagmanager.com/gtag/js"]')) loadGA();
    } else if (choice === 'essential') {
      denyGA();
    } else {
      showBanner();
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
