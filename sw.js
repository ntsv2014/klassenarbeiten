/* Service Worker: macht die Seite installierbar und hält die App-Dateien offline bereit.
   Daten (api.github.com) werden nie zwischengespeichert. */
const CACHE='klassenarbeiten-v100';
const FILES=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png','./qrcode.js','./gruss.json'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
/* nur eigene alte Stände löschen – alle Apps unter ntsv2014.github.io teilen sich den Speicher */
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('klassenarbeiten-v')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin||!u.pathname.includes('/klassenarbeiten/')) return;
  /* Manifest mit der gewählten Farbe, siehe leiste() in index.html */
  if(u.pathname.endsWith('/manifest.webmanifest')&&!u.search){e.respondWith(caches.open('klassenarbeiten-manifest').then(c=>c.match(u.href)).then(m=>m||fetch(e.request,{cache:'no-cache'})).catch(()=>caches.match(e.request)));return}
  e.respondWith(fetch(e.request,{cache:'no-cache'}).then(r=>{const c=r.clone();caches.open(CACHE).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request)));
});
/* Mitteilungen (z. B. Stundenplanänderungen) */
self.addEventListener('push',e=>{
  let d={};try{d=e.data?e.data.json():{}}catch{d={body:e.data&&e.data.text()}}
  e.waitUntil(self.registration.showNotification(d.title||'School Desk',{body:d.body||'',icon:'icon-192.png',badge:'icon-192.png',tag:d.tag||'klausuren',renotify:true,data:{url:d.url||'./'}}));
});
self.addEventListener('notificationclick',e=>{
  e.notification.close();
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{const c=cs.find(x=>x.url.includes('/klassenarbeiten/'));return c?c.focus():self.clients.openWindow(e.notification.data.url||'./')}));
});
