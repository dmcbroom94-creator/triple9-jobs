/* Blue Light Deals service worker — push only, no caching (site stays as-is). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('push', (e) => {
  let data = {};
  try { data = e.data ? e.data.json() : {}; } catch (_) { data = { body: e.data ? e.data.text() : '' }; }
  const title = data.title || 'Blue Light Deals 🚨';
  e.waitUntil(self.registration.showNotification(title, {
    body: data.body || 'New deals just dropped — tap to see today’s picks.',
    icon: '/assets/push-icon.svg',
    badge: '/assets/push-icon.svg',
    tag: data.tag || 'blue-light-deals',
    renotify: true,
    data: { url: data.url || 'https://triple9careers.co.uk/deals/' },
  }));
});

self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || 'https://triple9careers.co.uk/deals/';
  e.waitUntil(clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
    for (const w of wins) { if (w.url.startsWith('https://triple9careers.co.uk') && 'focus' in w) { w.navigate(url); return w.focus(); } }
    return clients.openWindow(url);
  }));
});

/* Browser rotated the subscription — re-register with the Worker. */
self.addEventListener('pushsubscriptionchange', (e) => {
  e.waitUntil((async () => {
    const keyRes = await fetch('https://triple9-deals-push.zolosmedia.workers.dev/vapid-public-key');
    const { key } = await keyRes.json();
    const sub = await self.registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: Uint8Array.from(atob(key.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)),
    });
    await fetch('https://triple9-deals-push.zolosmedia.workers.dev/subscribe', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(sub),
    });
  })());
});
