/* Derasty offline shell. No backend calls: only same-origin pages and static files. */
const VERSION = 6;
const CACHE_NAME = "derasty-v6";
const CORE_ASSETS = [
  "/",
  "/subjects",
  "/curriculum",
  "/stages",
  "/videos",
  "/quiz",
  "/sources",
  "/static/css/styles.css?v=" + VERSION,
  "/static/js/app.js?v=" + VERSION,
  "/static/js/pwa.js?v=" + VERSION,
  "/static/manifest.webmanifest?v=" + VERSION,
  "/static/icons/favicon.svg?v=" + VERSION,
  "/static/icons/icon-192.png?v=" + VERSION,
  "/static/icons/icon-512.png?v=" + VERSION,
  "/static/css/styles.css",
  "/static/js/app.js",
  "/static/js/pwa.js",
  "/static/manifest.webmanifest",
  "/static/icons/favicon.svg",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function (cache) {
      return cache.addAll(CORE_ASSETS);
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys.filter(function (key) { return key !== CACHE_NAME; }).map(function (key) {
          return caches.delete(key);
        })
      );
    }).then(function () {
      return self.clients.claim();
    })
  );
});

function cacheResponse(request, response) {
  if (response && response.ok) {
    const copy = response.clone();
    caches.open(CACHE_NAME).then(function (cache) { cache.put(request, copy); });
  }
  return response;
}

self.addEventListener("fetch", function (event) {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).then(function (response) {
        return cacheResponse(request, response);
      }).catch(function () {
        return caches.match(request).then(function (cached) {
          return cached || caches.match("/");
        });
      })
    );
    return;
  }

  event.respondWith(
    fetch(request).then(function (response) {
      return cacheResponse(request, response);
    }).catch(function () {
      return caches.match(request).then(function (cached) {
        return cached || caches.match(request.url.split("?")[0]);
      });
    })
  );
});
