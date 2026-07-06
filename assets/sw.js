// FYOA service worker v2 — native-feel PWA caching without the stale-shell trap.
//
// Strategy per request class:
//   • realtime/backend (/_event, /_upload, /api, /ping) — never intercepted
//   • navigations — network-first so deploys apply on next load; cached shell
//     ('/') only when offline
//   • static assets (hashed js/css, fonts, images, app.css) — stale-while-
//     revalidate: instant from cache, refreshed in the background
const VERSION = "fyoa-v3";
const SHELL = [
  "/",
  "/manifest.webmanifest",
  "/app.css",
  "/favicon.ico",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];
const STATIC_RE = /\.(?:js|mjs|css|png|svg|ico|woff2?|webp|jpg)$/;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return;
  if (/^\/(_event|_upload|api|ping)/.test(url.pathname)) return;

  if (e.request.mode === "navigate") {
    e.respondWith(
      fetch(e.request)
        .then((res) => {
          const copy = res.clone();
          caches.open(VERSION).then((cache) => cache.put(e.request, copy));
          return res;
        })
        .catch(() => caches.match(e.request).then((hit) => hit || caches.match("/"))),
    );
    return;
  }

  if (STATIC_RE.test(url.pathname)) {
    e.respondWith(
      caches.match(e.request).then((hit) => {
        const network = fetch(e.request).then((res) => {
          if (res && res.status === 200) {
            const copy = res.clone();
            caches.open(VERSION).then((cache) => cache.put(e.request, copy));
          }
          return res;
        });
        // Cache hit → serve instantly, revalidate in the background. Cache miss →
        // await the network. Never resolve with `undefined` (that throws
        // "Failed to convert value to 'Response'"): fall back to the cached copy,
        // else let the genuine network error surface.
        if (hit) {
          e.waitUntil(network.catch(() => {}));
          return hit;
        }
        return network;
      }),
    );
  }
});
