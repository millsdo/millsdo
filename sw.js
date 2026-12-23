// MEM Approach service worker: lets the site install as an app. Always goes to the network first (the data is live);
// only the page shell and icons are kept, so a dropped connection shows the last page instead of an error.
const SHELL = 'mem-shell-v3';
const SHELL_FILES = ['/', '/icon-192.png', '/icon-512.png', '/icon-maskable-512.png', '/manifest.webmanifest'];
self.addEventListener('install', e => {
  // one file failing (a slow network) shouldn't block installing; each is added on its own
  e.waitUntil(caches.open(SHELL).then(c => Promise.all(SHELL_FILES.map(f => c.add(f).catch(() => {})))));
  self.skipWaiting();
});
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== SHELL).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // live data and server scripts always go straight to the network, never into the cache
  if (u.pathname.startsWith('/api/') || u.pathname.startsWith('/data/') || u.pathname.endsWith('.php')) return;
  // only the app page itself is kept for offline use
  if (e.request.mode === 'navigate' && (u.pathname === '/' || u.pathname === '/index.html')){
    e.respondWith(fetch(e.request).then(r => {
      if (r.ok && r.type === 'basic'){ const c = r.clone(); e.waitUntil(caches.open(SHELL).then(s => s.put('/', c))); }
      return r;
    }).catch(() => caches.match('/')));
    return;
  }
  // icons and the app manifest: network first, the kept copy when offline
  if (SHELL_FILES.includes(u.pathname) && u.pathname !== '/'){
    e.respondWith(fetch(e.request).catch(() => caches.match(u.pathname)));
  }
});
