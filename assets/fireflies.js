(function(){
 if(window.__ff2Started) return; window.__ff2Started = true;
 const D = document;
 const old = D.getElementById('ff-canvas'); if(old) old.remove();
 const app = D.querySelector('.stApp') || D.body;
 function mk(id, z){
  let c = D.getElementById(id);
  if(!c){
   c = D.createElement('canvas'); c.id = id;
   c.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;pointer-events:none;z-index:' + z + ';';
   app.appendChild(c);
  }
  return c;
 }
 const cvB = mk('ff-back', 0), cvF = mk('ff-front', 5);
 const cB = cvB.getContext('2d'), cF = cvF.getContext('2d');
 let W = 0, H = 0;
 function resize(){
  const d = window.devicePixelRatio || 1;
  W = window.innerWidth; H = window.innerHeight;
  [[cvB, cB], [cvF, cF]].forEach(function(p){
   p[0].width = W*d; p[0].height = H*d; p[1].setTransform(d,0,0,d,0,0);
  });
 }
 resize(); window.addEventListener('resize', resize);
 function cfg(){ return window.__ffcfg || {n:20, b:0.8}; }
 const PAL = [[255,246,214],[255,214,140],[255,184,102],[245,170,140],[255,230,170]];
 const MAX = 100, parts = [];
 for(let i=0;i<MAX;i++){
  const front = Math.random() < 0.4;
  parts.push({x:Math.random()*W, y:Math.random()*H, ang:Math.random()*6.283,
   spd:6+Math.random()*9, front:front,
   size: front ? 2.2+Math.random()*2.4 : 1.3+Math.random()*1.6,
   dim: front ? 1 : 0.75,
   col: PAL[Math.floor(Math.random()*PAL.length)],
   pulse:0.35+Math.random()*0.6, phase:Math.random()*6.283,
   vis:0, ovx:0, ovy:0, g:false, orb:0, boost:0});
 }
 const mouse = {x:-9999, y:-9999};
 D.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
 D.documentElement.addEventListener('mouseleave', () => { mouse.x = -9999; mouse.y = -9999; });
 let hov = null;
 function release(){ parts.forEach(p => p.g = false); hov = null; }
 function gather(el){
  const r = el.getBoundingClientRect();
  const cx = r.left + r.width/2, cy = r.top + r.height/2;
  const n = Math.max(Math.round(cfg().n), 1);
  parts.slice(0, n)
   .map(p => ({p:p, d:(p.x-cx)*(p.x-cx)+(p.y-cy)*(p.y-cy)}))
   .sort((a,b) => a.d - b.d).slice(0, 7)
   .forEach((o,i) => { o.p.g = true; o.p.orb = i/7*6.283; });
 }
 D.addEventListener('mouseover', e => {
  const c = e.target.closest ? e.target.closest('.moth-card') : null;
  if(c !== hov){ release(); if(c){ hov = c; gather(c); } }
 });
 let last = performance.now();
 function frame(now){
  const dt = Math.min((now-last)/1000, 0.05); last = now;
  const t = now/1000, c = cfg(), n = c.n;
  if(hov && !hov.isConnected) release();
  let cx = 0, cy = 0, rw = 0, rh = 0;
  if(hov){
   const r = hov.getBoundingClientRect();
   cx = r.left + r.width/2; cy = r.top + r.height/2;
   rw = r.width/2 + 16; rh = r.height/2 + 16;
  }
  cB.clearRect(0, 0, W, H); cF.clearRect(0, 0, W, H);
  for(let i=0;i<MAX;i++){
   const p = parts[i], want = i < n ? 1 : 0;
   p.vis += (want - p.vis) * Math.min(dt*1.5, 1);
   if(p.vis < 0.01 && !want) continue;
   p.ang += (Math.random()-0.5) * 1.2 * dt;
   p.x += Math.cos(p.ang)*p.spd*dt + p.ovx*dt;
   p.y += Math.sin(p.ang)*p.spd*dt + p.ovy*dt;
   if(p.g && hov){
    const a = p.orb + t*0.5;
    const tx = cx + Math.cos(a)*rw, ty = cy + Math.sin(a)*rh;
    p.ovx += (tx-p.x)*3*dt; p.ovy += (ty-p.y)*3*dt;
    p.boost += (1-p.boost)*dt*3;
   } else {
    p.boost += (0-p.boost)*dt*2;
    const dx = p.x-mouse.x, dy = p.y-mouse.y, d = Math.hypot(dx, dy);
    if(d < 150 && d > 0.1){
     const f = (1-d/150)*320;
     p.ovx += dx/d*f*dt; p.ovy += dy/d*f*dt;
    }
   }
   const damp = Math.exp(-(p.g ? 3.5 : 1.6)*dt);
   p.ovx *= damp; p.ovy *= damp;
   if(p.x < -30) p.x = W+30; if(p.x > W+30) p.x = -30;
   if(p.y < -30) p.y = H+30; if(p.y > H+30) p.y = -30;
   const pulse = 0.5 + 0.5*Math.sin(t*p.pulse*2 + p.phase);
   let a = c.b * p.vis * p.dim * (0.12 + 0.78*pulse);
   a = Math.min(a * (1 + 0.7*p.boost), 1);
   const r = p.size * (5 + 3*p.boost);
   const col = p.col, rgb = col[0] + ',' + col[1] + ',' + col[2];
   const ctx = (p.front || p.g) ? cF : cB;
   const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r);
   g.addColorStop(0, 'rgba(255,248,226,' + a + ')');
   g.addColorStop(0.3, 'rgba(' + rgb + ',' + (a*0.5) + ')');
   g.addColorStop(1, 'rgba(' + rgb + ',0)');
   ctx.fillStyle = g;
   ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 6.283); ctx.fill();
  }
  requestAnimationFrame(frame);
 }
 requestAnimationFrame(frame);
})();