// App shell offline; data always fresh from the network (the page caches the last data itself).
const C = "studio-v68", SHELL = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "d3d.js"];
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;          // ntfy calls go straight to the network
  e.respondWith(fetch(e.request).then(r => { const cp = r.clone(); caches.open(C).then(c => c.put(e.request, cp)); return r; }).catch(() => caches.match(e.request)));
});

self.addEventListener("push", e => { let d = {}; try{ d = e.data.json(); }catch(x){}
  e.waitUntil(self.registration.showNotification(d.title || "Studio", {body: d.body || "", tag: d.tag, renotify: !!d.tag, icon: "icon-192.png", badge: "icon-192.png"})); });
self.addEventListener("notificationclick", e => { e.notification.close();
  e.waitUntil(clients.matchAll({type:"window"}).then(w => { if (!w.length) return clients.openWindow("./"); w[0].postMessage("push"); return w[0].focus(); })); });
