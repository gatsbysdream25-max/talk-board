// Talk Board offline cache. App files load from the cache first so the board
// opens instantly with no internet; updates download in the background and
// show up the next time the app is opened.
const V = 'tb-__VERSION__';
const IMG = 'tb-photos';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'library.json', 'photos.json', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== V && k !== IMG).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// The page asks us to keep a copy of a web photo it could not copy itself.
self.addEventListener('message', e => {
  const url = e.data && e.data.keep;
  if (!url) return;
  e.waitUntil(caches.open(IMG).then(c => fetch(url, { mode: 'no-cors' }).then(r => c.put(url, r))).catch(() => {}));
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin === location.origin) {
    const key = r.mode === 'navigate' ? 'index.html' : r;
    e.respondWith(caches.open(V).then(async c => {
      const hit = await c.match(key, { ignoreSearch: true });
      const net = fetch(r).then(res => { if (res.ok) c.put(key, res.clone()); return res; });
      if (hit) { try { e.waitUntil(net.catch(() => {})); } catch (_) { net.catch(() => {}); } return hit; }
      return net;
    }));
    return;
  }
  if (r.destination === 'image') {
    e.respondWith(caches.open(IMG).then(async c => (await c.match(r.url)) || fetch(r)));
  }
});
