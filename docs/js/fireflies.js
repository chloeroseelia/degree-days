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
 const cvB = mk('ff-back', 1), cvF = mk('ff-front', 3);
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
 function cfg(){ return window.__ffcfg || {n:7, b:0.8, m:0}; }
 const calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 const PAL = [[255,246,214],[255,214,140],[255,184,102],[245,170,140],[255,230,170]];
 const BAND = 1000, bands = [];
 function addPart(band, index){
  const front = Math.random() < 0.4;
  band.push({x:Math.random()*W, y:(index + Math.random())*BAND, ang:Math.random()*6.283,
   spd:6+Math.random()*9, front:front,
   size: front ? 2.2+Math.random()*2.4 : 1.3+Math.random()*1.6,
   dim: front ? 1 : 0.75,
   col: PAL[Math.floor(Math.random()*PAL.length)],
   pulse:0.35+Math.random()*0.6, phase:Math.random()*6.283,
   vis:0, ovx:0, ovy:0, g:false, orb:0, boost:0});
 }
 function updateBands(n){
  const count = Math.ceil(Math.max(D.documentElement.scrollHeight, D.body.scrollHeight, H)/BAND);
  while(bands.length < count) bands.push([]);
  for(let i=0;i<count;i++){
   while(bands[i].length < n) addPart(bands[i], i);
  }
  return count;
 }

 // Painted moths: pale, ghostly silhouettes that flutter toward the lights
 const MAXM = 8, moths = [];
 for(let i=0;i<MAXM;i++){
  moths.push({x:Math.random()*W, y:Math.random()*H, h:Math.random()*6.283,
   spd:34+Math.random()*26, size:9+Math.random()*7, flap:Math.random()*6.283,
   fr:16+Math.random()*8, phase:Math.random()*6.283, vis:0, target:null, rt:0});
 }
 function drawMoth(ctx, m, a, scrollY){
  const s = m.size, f = 0.3 + 0.7*Math.abs(Math.sin(m.flap));
  ctx.save();
  ctx.translate(m.x, m.y - scrollY); ctx.rotate(m.h + Math.PI/2);
  ctx.fillStyle = 'rgba(208,203,236,' + (a*0.55) + ')';
  ctx.strokeStyle = 'rgba(255,214,140,' + (a*0.45) + ')';
  ctx.lineWidth = 0.8;
  for(const side of [-1, 1]){
   ctx.save(); ctx.scale(side*f, 1);
   ctx.beginPath();
   ctx.moveTo(0, -s*0.15);
   ctx.bezierCurveTo(s*0.5, -s*0.95, s*1.35, -s*0.75, s*1.25, -s*0.1);
   ctx.bezierCurveTo(s*1.1, s*0.25, s*0.4, s*0.15, 0, s*0.05);
   ctx.fill(); ctx.stroke();
   ctx.beginPath();
   ctx.moveTo(0, s*0.05);
   ctx.bezierCurveTo(s*0.6, s*0.05, s*1.0, s*0.4, s*0.8, s*0.85);
   ctx.bezierCurveTo(s*0.5, s*0.95, s*0.15, s*0.6, 0, s*0.3);
   ctx.fill(); ctx.stroke();
   ctx.restore();
  }
  ctx.fillStyle = 'rgba(190,184,222,' + (a*0.9) + ')';
  ctx.beginPath(); ctx.ellipse(0, 0, s*0.09, s*0.42, 0, 0, 6.283); ctx.fill();
  ctx.strokeStyle = 'rgba(255,214,140,' + (a*0.5) + ')';
  ctx.beginPath();
  ctx.moveTo(0, -s*0.4); ctx.lineTo(s*0.25, -s*0.78);
  ctx.moveTo(0, -s*0.4); ctx.lineTo(-s*0.25, -s*0.78);
  ctx.stroke();
  ctx.restore();
 }

 const mouse = {x:-9999, y:-9999};
 D.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
 D.documentElement.addEventListener('mouseleave', () => { mouse.x = -9999; mouse.y = -9999; });
 let hov = null;
 function release(){ bands.forEach(b => b.forEach(p => p.g = false)); hov = null; }
 function gather(el){
  const r = el.getBoundingClientRect();
  const cx = r.left + r.width/2, cy = r.top + r.height/2 + window.scrollY;
  const n = Math.max(Math.round(cfg().n*2*BAND/H), 1);
  bands.slice(0, updateBands(n)).flatMap(b => b.slice(0, n))
   .map(p => ({p:p, d:(p.x-cx)*(p.x-cx)+(p.y-cy)*(p.y-cy)}))
   .sort((a,b) => a.d - b.d).slice(0, 7)
   .forEach((o,i) => { o.p.g = true; o.p.orb = i/7*6.283; });
 }
 D.addEventListener('mouseover', e => {
  const c = e.target.closest ? e.target.closest('.moth-card') : null;
  if(c !== hov){ release(); if(c){ hov = c; gather(c); } }
 });
 let last = performance.now(), speed = 1;
 function frame(now){
  const dt = Math.min((now-last)/1000, 0.05); last = now;
  const t = now/1000, c = cfg(), scrollY = window.scrollY;
  // drift speed follows the forecast (slower on poor nights), easing over about a second and a half
  speed += ((calm ? 1 : (c.s || 1)) - speed) * Math.min(dt*1.5, 1);
  const n = Math.max(Math.round(c.n*2*BAND/H), 1), bandCount = updateBands(n);
  const pageHeight = Math.max(D.documentElement.scrollHeight, D.body.scrollHeight, H);
  if(hov && !hov.isConnected) release();
  let cx = 0, cy = 0, rw = 0, rh = 0;
  if(hov){
   const r = hov.getBoundingClientRect();
   cx = r.left + r.width/2; cy = r.top + r.height/2 + scrollY;
   rw = r.width/2 + 16; rh = r.height/2 + 16;
  }
  cB.clearRect(0, 0, W, H); cF.clearRect(0, 0, W, H);
  for(let bandIndex=0;bandIndex<bandCount;bandIndex++){
   const band = bands[bandIndex];
   for(let i=0;i<band.length;i++){
    const p = band[i], want = i < n ? 1 : 0;
    p.vis += (want - p.vis) * Math.min(dt*1.5, 1);
    if(p.vis < 0.01 && !want) continue;
    p.ang += (Math.random()-0.5) * 1.2 * dt;
    p.x += Math.cos(p.ang)*p.spd*speed*dt + p.ovx*dt;
    p.y += Math.sin(p.ang)*p.spd*speed*dt + p.ovy*dt;
    if(p.g && hov){
     const a = p.orb + t*0.5;
     const tx = cx + Math.cos(a)*rw, ty = cy + Math.sin(a)*rh;
     p.ovx += (tx-p.x)*3*dt; p.ovy += (ty-p.y)*3*dt;
     p.boost += (1-p.boost)*dt*3;
    } else {
     p.boost += (0-p.boost)*dt*2;
     const dx = p.x-mouse.x, dy = p.y-scrollY-mouse.y, d = Math.hypot(dx, dy);
     if(d < 150 && d > 0.1){
      const f = (1-d/150)*320;
      p.ovx += dx/d*f*dt; p.ovy += dy/d*f*dt;
     }
    }
    const damp = Math.exp(-(p.g ? 3.5 : 1.6)*dt);
    p.ovx *= damp; p.ovy *= damp;
    if(p.x < -30) p.x = W+30; if(p.x > W+30) p.x = -30;
    if(p.y < -30) p.y = pageHeight+30; if(p.y > pageHeight+30) p.y = -30;
    const pulse = 0.5 + 0.5*Math.sin(t*p.pulse*2 + p.phase);
    let a = c.b * p.vis * p.dim * (0.12 + 0.78*pulse);
    a = Math.min(a * (1 + 0.7*p.boost), 1);
    const r = p.size * (5 + 3*p.boost);
    const y = p.y - scrollY;
    if(y < -r || y > H+r) continue;
    const col = p.col, rgb = col[0] + ',' + col[1] + ',' + col[2];
    // every light stays behind the cards, except the few gathering around a hovered moth card
    const ctx = p.g ? cF : cB;
    const g = ctx.createRadialGradient(p.x, y, 0, p.x, y, r);
    g.addColorStop(0, 'rgba(255,248,226,' + a + ')');
    g.addColorStop(0.3, 'rgba(' + rgb + ',' + (a*0.5) + ')');
    g.addColorStop(1, 'rgba(' + rgb + ',0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(p.x, y, r, 0, 6.283); ctx.fill();
   }
  }

  // The painted moths
  const mc = calm ? 0 : (c.m || 0);
  for(let i=0;i<MAXM;i++){
   const m = moths[i], w = i < mc ? 1 : 0;
   m.vis += (w - m.vis) * Math.min(dt*0.8, 1);
   if(m.vis < 0.02 && !w) continue;
   m.rt -= dt;
   if(m.rt <= 0){
    const pool = bands.slice(0, bandCount).flatMap(b => b.slice(0, n))
     .filter(p => p.vis > 0.3 && Math.abs(p.y - m.y) < H);
    m.target = pool.length ? pool[Math.floor(Math.random()*pool.length)] : null;
    m.rt = 3 + Math.random()*5;
   }
   const p = m.target;
   if(!p) continue;
   const dx = p.x - m.x, dy = p.y - m.y, d = Math.hypot(dx, dy) || 1;
   const tgt = Math.atan2(dy, dx) + Math.sin(t*1.6 + m.phase)*(d < 90 ? 1.6 : 0.7);
   let da = tgt - m.h; da = Math.atan2(Math.sin(da), Math.cos(da));
   m.h += da * Math.min(dt*2.4, 1);
   const sp = d < 70 ? m.spd*0.5 : m.spd;
   m.x += Math.cos(m.h)*sp*dt; m.y += Math.sin(m.h)*sp*dt;
   const mx = m.x - mouse.x, my = m.y - scrollY - mouse.y, md = Math.hypot(mx, my);
   if(md < 120 && md > 0.1){
    m.x += mx/md*(1-md/120)*180*dt; m.y += my/md*(1-md/120)*180*dt;
   }
   m.flap += dt*m.fr*(d < 70 ? 0.8 : 1);
   if(m.x < -40) m.x = W+40; if(m.x > W+40) m.x = -40;
   if(m.y < -40) m.y = pageHeight+40; if(m.y > pageHeight+40) m.y = -40;
   drawMoth(cF, m, 0.75*m.vis, scrollY);
  }
  requestAnimationFrame(frame);
 }
 requestAnimationFrame(frame);
})();