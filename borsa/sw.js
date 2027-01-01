// Önce ağ, olmazsa son kayıtlı kopya.
const AD = "borsa-1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(clients.claim()));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || !(u.pathname.startsWith("/borsa/") || u.pathname.includes("/borsa-veri/") || u.pathname.includes("/borsa-canli/"))) return;
  const a = u.origin + u.pathname;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const k = r.clone(); e.waitUntil(caches.open(AD).then(c => c.put(a, k))); } return r; }).catch(async () => (await caches.match(a)) || Response.error()));
});
