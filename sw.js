// app: newest from the network, saved copy when offline or slow. Map tiles already seen are kept for reuse.
const APP='app-1',MAP='map-1',LIMIT=900;
self.addEventListener('install',e=>e.waitUntil(caches.open(APP).then(c=>c.addAll(['./','manifest.webmanifest','icon-192.png'])).then(()=>skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==APP&&x!==MAP).map(x=>caches.delete(x)))).then(()=>clients.claim())));
async function page(q){const c=await caches.open(APP),old=await c.match('./'),net=fetch(q).then(r=>{if(r.ok)c.put('./',r.clone());return r});if(!old)return net;return Promise.race([net.catch(()=>old),new Promise(r=>setTimeout(()=>r(old.clone()),4000))])}
async function tile(q){const c=await caches.open(MAP),old=await c.match(q);if(old)return old;const r=await fetch(q);if(r.ok){await c.put(q,r.clone());const k=await c.keys();if(k.length>LIMIT)await Promise.all(k.slice(0,100).map(x=>c.delete(x)))}return r}
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET')return;if(e.request.mode==='navigate'&&u.origin===location.origin)e.respondWith(page(e.request));else if(u.hostname==='tiles.openfreemap.org')e.respondWith(tile(e.request))});
