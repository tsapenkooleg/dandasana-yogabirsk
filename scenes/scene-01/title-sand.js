/* A scroll-addressed sand material. Camera lives in scene.js, this only reads its progress.
   Each raster grain has its own stop/contact, trajectory and lifetime; not a scanline mask. */
(() => {
 'use strict';
 const T={delay:.29,lastRelease:.77,limit:.976,fall:227},room=document.querySelector('#room'),title=document.querySelector('#name'),
       bitmap=title.querySelector('.word'),canvas=title.querySelector('.sand-fall'),
       reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const ctx=canvas.getContext('2d',{alpha:true,willReadFrequently:true});if(!ctx)return;
 const clamp=x=>Math.min(1,Math.max(0,x));
 function ease(a,b,x){let t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
 const rand=n=>{n=(n^0x7f4a7c15)>>>0;n=Math.imul(n^(n>>>16),0x45d9f3b);n=Math.imul(n^(n>>>16),0x45d9f3b);return ((n^(n>>>16))>>>0)/4294967296};
 let observer,last=-1,L=null,metrics={phase:'whole',progress:0};
 function init(){
  const w=bitmap.naturalWidth,h=bitmap.naturalHeight,H=h+T.fall;if(!w||!h)return;
  canvas.width=w;canvas.height=H;ctx.drawImage(bitmap,0,0);
  const src=ctx.getImageData(0,0,w,h).data,buffer=ctx.createImageData(w,H);
  ctx.clearRect(0,0,w,H);
  const cells=[],particles=[],tot=[0,0,0,0];
  const base=new Float32Array(w),bottom=new Float32Array(w);
  for(let x=0;x<w;x++)for(let y=h-2;y>0;y--)if(src[(y*w+x)*4+3]>154){base[x]=y;break}
  for(let x=0;x<w;x++){
   let q=0;for(let i=Math.max(0,x-22);i<=Math.min(x+22,w-1);i++)q=Math.max(q,base[i]);
   bottom[x]=q||h-9;
  }
  for(let y=1;y<h-1;y++){
   for(let x=1;x<w-1;x++){
    const i=y*w+x,k=4*i,a=src[k+3];if(!a)continue;
    // Fracture morphology has nonparallel local profiles, with a stochastic moment even between neighbors.
    // Lower faces erode first, independent of letter order.
    const yy=clamp(1-(bottom[x]-y)/148);
    const local=.50+.23*Math.sin(x*.064+y*.043)+.14*Math.sin(x*.149-y*.040)+.10*Math.cos(x*.028+y*.079);
    const tempo=.59*(1-yy)+.25*local+.16*rand(i*13+2671);
    const at=T.delay+(T.lastRelease-T.delay)*tempo, band=Math.min(3,x*4/w|0);
    const cv={k,at,a,solid:a>=128,band};
    cells.push(cv);if(cv.solid)++tot[band];
    if(a>=112&&rand(i*7+383)>.59){
     // More grains detach from edges exposed on the lower face; sizes remain sub/single-pixel.
     const life=Math.min(.207+.102*rand(i*23+911),T.limit-at);
     const edge=a<184;
     particles.push({x,y,k,at,life,band,vx:(rand(i*31+53)-.46)*(edge?40:31),vy:10.5+22*rand(i*19+239),
       g:85+103*rand(i*41+1271),spin:3.6*(rand(i*29+677)-.5),phase:6.284*rand(i*43+3107),
       alpha:(.60+.37*rand(i*37+6271))*Math.min(1,a/180),size:rand(i*47+443)>.76?1.16:.85});
    }
   }
  }
  L={w,h,H,src,buffer,cells,particles,tot};
  observer=new MutationObserver(update);observer.observe(room,{attributes:true,attributeFilter:['data-progress']});
  reduced.addEventListener('change',update);update();
 }
 function paint(p){
  if(!L)return;
  if(p===last)return;last=p;
  if(p<=T.delay||reduced.matches){
   title.classList.remove('crumbling');
   metrics={phase:'whole',progress:p,remaining:L.tot.slice(),falling:[0,0,0,0],samples:L.particles.length};
   return;
  }
  const {w,H,src,buffer,cells,particles}=L,dst=buffer.data;
  dst.fill(0);const flying=[0,0,0,0],remaining=[0,0,0,0];
  if(p<T.limit){
   for(const c of cells){
    const opacity=p<c.at?.9999:1-ease(c.at,c.at+.018,p);if(!opacity)continue;
    const k=c.k;dst[k]=src[k];dst[k+1]=src[k+1];dst[k+2]=src[k+2];dst[k+3]=c.a*opacity;
    if(c.solid&&opacity>.5)++remaining[c.band];
   }
   const mobile=canvas.clientWidth<360;
   function splat(x,y,alpha,k){
    if(x<0||x>=w||y<0||y>=H)return;const j=(y*w+x)*4, a0=dst[j+3]/255;
    if(a0>=.988)return;
    const a=alpha+(1-alpha)*a0;if(a<.02)return;
    for(let c=0;c<3;c++)dst[j+c]=(src[k+c]*alpha+dst[j+c]*a0*(1-alpha))/a;
    dst[j+3]=255*a;
   }
   for(const g of particles){
    const age=(p-g.at)/g.life;if(age<=0||age>=1)continue;
    const visibility=ease(0,.075,age)*(1-ease(.74,1,age))*g.alpha;
    const x=g.x+g.vx*age+g.spin*Math.sin(g.phase+age*2.1)*age;
    const y=g.y+g.vy*age+g.g*age*age;
    if(visibility<.03||y>=H-1||x<0||x>=w-1)continue;
    ++flying[g.band];const ix=x|0,iy=y|0,fx=x-ix,fy=y-iy,col=Math.min(.97,visibility*g.size*(mobile?1.25:1.08));
    splat(ix,iy,(1-fx)*(1-fy)*col,g.k);splat(ix+1,iy,fx*(1-fy)*col,g.k);
    splat(ix,iy+1,(1-fx)*fy*col,g.k);splat(ix+1,iy+1,fx*fy*col,g.k);
   }
  }
  ctx.putImageData(buffer,0,0);
  title.classList.add('crumbling');
  metrics={phase:p>=T.limit?'gone':'sand',progress:p,remaining,falling:flying,samples:particles.length};
 }
 function update(){const p=reduced.matches?0:clamp(Number(room.dataset.progress)||0);paint(p)}
 if(bitmap.complete&&bitmap.naturalWidth)init();else bitmap.addEventListener('load',init,{once:true});
 window.addEventListener('pagehide',e=>{if(!e.persisted){observer?.disconnect();reduced.removeEventListener('change',update)}});
 Object.defineProperty(window,'titleReview',{value:Object.freeze({timing:Object.freeze({...T}),snapshot:()=>({...metrics})})});
})();
