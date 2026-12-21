'use strict';
const root=document.documentElement, room=document.querySelector('.room'),reduced=matchMedia('(prefers-reduced-motion: reduce)');
let pending=false;
function paint(){pending=false;let p=Math.min(1,Math.max(0,scrollY/Math.max(1,innerHeight)));root.style.setProperty('--drift',reduced.matches?'0px':(-p*6).toFixed(2)+'px');}
function requestPaint(){if(!pending){pending=true;requestAnimationFrame(paint)}}
addEventListener('scroll',requestPaint,{passive:true});reduced.addEventListener('change',requestPaint);paint();
for(const panel of document.querySelectorAll('details')){panel.addEventListener('keydown',e=>{if(e.key==='Escape'&&panel.open){e.preventDefault();panel.open=false;panel.querySelector('summary').focus({preventScroll:true})}})}


const lead=document.querySelector('.approach');
function showEntry(){document.body.classList.add('entry');root.style.setProperty('--return','0');window.scrollTo(0,0);setMix();document.querySelector('.approach a').focus({preventScroll:true})}
function setMix(){if(!document.body.classList.contains('entry'))return;let x=Math.min(1,Math.max(0,scrollY/Math.max(1,lead.offsetHeight*.88)));x=reduced.matches?(x>=.5?1:0):x*x*(3-2*x);root.style.setProperty('--return',x.toFixed(5))}
document.querySelector('.replay').addEventListener('click',e=>{e.preventDefault();showEntry()});
document.querySelector('.approach a').addEventListener('click',e=>{e.preventDefault();document.querySelector('.opening').scrollIntoView({behavior:reduced.matches?'instant':'smooth'});document.querySelector('h1').focus({preventScroll:true})});
if(location.hash==='#vhod')showEntry();
addEventListener('scroll',setMix,{passive:true});addEventListener('resize',setMix);reduced.addEventListener('change',setMix);

// Animate each plate on first entrance only. Later scrolling is completely native.
if('IntersectionObserver' in window&&!reduced.matches){
 const observer=new IntersectionObserver(entries=>{
  for(const entry of entries){if(!entry.isIntersecting)continue;const el=entry.target;
   observer.unobserve(el);if(!reduced.matches&& !el.matches(':focus-within')){
    el.dataset.enter='running';el.addEventListener('animationend',e=>{
      if(e.target===el)delete el.dataset.enter;
    },{once:true});
   }
  }
 },{threshold:.21});
 document.querySelectorAll('.pane').forEach(el=>observer.observe(el));
 reduced.addEventListener('change',()=>{if(reduced.matches){observer.disconnect();document.querySelectorAll('.pane[data-enter]').forEach(el=>delete el.dataset.enter)}});
}
