/* The external envelope reads R4 but does not write to the camera or title. */
(() => {
 'use strict';
 const $=s=>document.querySelector(s),room=$('#room'),journey=$('#journey'),track=$('#s2-track'),ui=$('#s2');
 const rm=matchMedia('(prefers-reduced-motion: reduce)');
 const sections=[['.s2-intro','i'],['.s2-header','h'],['.s2-practice','a'],['.s2-philosophy','b']].map(([s,v])=>[$(s),v]);
 const links=Array.from(ui.querySelectorAll('nav a')),bounds={ramilya:.89,practice:1.51,philosophy:1.8};
 const clamp=x=>Math.max(0,Math.min(1,x)),ease=(x,a,b)=>{const n=clamp((x-a)/(b-a));return n*n*(3-2*n)};
 let raf=0,h=1,stop=0,gateAt=null;
 function measure(){
   h=room.clientHeight||innerHeight;stop=Math.max(0,journey.offsetHeight-h);
   for(const [id,f] of Object.entries(bounds))document.getElementById(id).style.top=(stop+f*h-track.offsetTop)+'px';
   schedule();
 }
 function draw(t){
   raf=0;
   const reduce=rm.matches,q=(scrollY-stop)/h;
   // A native End/anchor jump must finish camera inertia and every last grain first.
   const atRest=reduce||(!room.dataset.ready&&!document.documentElement.classList.contains('motion'))||
     (Number(room.dataset.progress)>=1 && window.titleReview?.snapshot().phase==='gone');
   if(q<=0||!atRest)gateAt=null;else if(gateAt===null)gateAt=t;
   const gate=gateAt===null?0:(reduce?1:ease(t-gateAt,0,350));
   const reveal=(a,b)=>gate*(reduce?+(q>=(a+b)/2):ease(q,a,b));
   const val={f:reveal(.17,.75),i:reveal(.33,.87),h:reveal(.61,1.02),a:reveal(1.03,1.49),b:reveal(1.27,1.74)};
   document.documentElement.classList.toggle('s2-reduced-next',reduce&&q>.10);
   for(const [k,v] of Object.entries(val))ui.style.setProperty('--'+k,v.toFixed(5));
   const visible=val.f>0||val.i>0;ui.toggleAttribute('data-on',visible);
   ui.inert=!visible;ui.setAttribute('aria-hidden',String(!visible));
   for(const [el,key] of sections)el.inert=val[key]<.50;
   const current=val.b>.88?'#philosophy':val.a>.85?'#practice':'#ramilya';
   for(const a of links)if(a.getAttribute('href')===current)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
   if(atRest&&q>0&&!reduce&&t-gateAt<350)schedule();
 }
 function schedule(){if(!raf)raf=requestAnimationFrame(draw)}
 new MutationObserver(schedule).observe(room,{attributes:true,attributeFilter:['data-ready','data-progress']});
 new ResizeObserver(measure).observe(room);
 window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',measure,{passive:true});
 rm.addEventListener('change',()=>{gateAt=null;measure()});window.addEventListener('pageshow',measure);measure();
})();
