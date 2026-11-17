(function(){
 if(window.__ddStarted) return; window.__ddStarted = true;
 const D = document;
 let want, wantAt = 0;
 function serverOpen(){ return !!D.querySelector('.dd-state.on'); }
 function apply(open){
  const el = D.querySelector('.st-key-pickreveal');
  if(el) el.classList.toggle('dd-open', open);
 }
 D.addEventListener('click', function(e){
  const b = e.target.closest ? e.target.closest('button') : null;
  if(!b) return;
  const t = (b.textContent || '').trim();
  if(t === 'Pick a date'){ want = true; wantAt = Date.now(); apply(true); }
  else if(t === 'Tonight' || t === 'Tomorrow' || t === 'This weekend'){
   want = false; wantAt = Date.now(); apply(false);
  }
 }, true);
 setInterval(function(){
  const now = serverOpen();
  if(want !== undefined && (want === now || Date.now() - wantAt > 4000)) want = undefined;
  apply(want !== undefined ? want : now);
 }, 250);
})();