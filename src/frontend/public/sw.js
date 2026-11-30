const CACHE_NAME = "wasilah-fiqh-shell-v1";
const PRECACHE_URLS = [
  "/offline.html",
  "/icons/icon.svg",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];

const API_PREFIXES = [
  "/api/",
  "/ask",
  "/health",
  "/corpus/",
  "/hitl/",
  "/audit/",
  "/admin/",
  "/citations/",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== CACHE_NAME)
            .map((oldKey) => caches.delete(oldKey))
        )
      )
      .then(() => self.clients.claim())
  );
});

function isBypassRequest(requestUrl, request) {
  if (request.method !== "GET") return true;
  if (requestUrl.origin !== self.location.origin) return true;
  if (requestUrl.port === "8000" || requestUrl.port === "8001") return true;
  if (requestUrl.pathname === "/sw.js" || requestUrl.pathname === "/manifest.webmanifest") {
    return true;
  }
  return API_PREFIXES.some((prefix) => requestUrl.pathname.startsWith(prefix));
}

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (isBypassRequest(url, event.request)) {
    return;
  }

  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request).catch(async () => {
        const cached = await caches.match("/offline.html");
        return cached || Response.error();
      })
    );
    return;
  }

  if (
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/icons/") ||
    url.pathname === "/favicon.ico"
  ) {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        const fetchPromise = fetch(event.request)
          .then((response) => {
            if (response && response.ok) {
              const copy = response.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
            }
            return response;
          })
          .catch(() => cached);
        return cached || fetchPromise;
      })
    );
  }
});
