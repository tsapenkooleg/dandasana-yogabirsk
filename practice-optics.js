/* The card's optical stack has its own outline and does not drive scene geometry.
   Each normal map comes from its own contour, not from a supplied image. */
(() => {
 'use strict';
 if (!window.ResizeObserver || !CSS.supports('clip-path','path("M 0 0 L 10 0 L 0 10 Z")') ||
     !CSS.supports('backdrop-filter','blur(6px)')) return;
 const ns='http://www.w3.org/2000/svg', root=document.querySelector('#scene');
 const make=(tag,attrs={})=>{const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);return el};
 const clamp=(v,l,h)=>Math.max(l,Math.min(h,v)), fix=v=>(Math.round(v*100)/100).toString();
 const pair=(x,y)=>fix(x)+' '+fix(y);
 const defs=make('svg',{class:'glass-defs','aria-hidden':'true',width:0,height:0});root.prepend(defs);
 const variant=[{left:.95,right:.72,tilt:1,lead:.40},{left:1,right:.59,tilt:.79,lead:.27},{left:.68,right:.91,tilt:.81,lead:.57}];
 function outline(W,H,v,inset=0){
   const x0=1+inset*1.1,x1=W-1-inset*.81,y0=1+inset*.68,y1=H-1-inset*1.11,w=x1-x0,h=y1-y0;
   const g=clamp(Math.min(w*.081,h*.097),16,28);
   const A=g*v.left,B=g*v.right,C=g*.87,D=g*.58;
   const t=clamp(h*.022,3.2,7.5)*v.tilt;
   const P=(x,y)=>pair(x0+x,y0+y);
   return [
    'M',P(A,1.4),'C',P(w*.27,0),P(w*.67,t*.58),P(w-B,t),
    'C',P(w-B*.31,t+1),P(w,t+B*.53),P(w,t+B),
    'C',P(w+.3,h*.47),P(w-2.2,h*.70),P(w-1,h-C-2),
    'C',P(w-1,h-C*.29-2),P(w-C*.33,h-3),P(w-C,h-2),
    'C',P(w*.64,h-t*.35-1),P(w*.30,h+.1),P(D,h),
    'C',P(D*.31,h),P(-.1,h-D*.42),P(0,h-D),
    'C',P(1.05,h*.63),P(.5,h*.42),P(0,A+2),
    'C',P(-.5,A*.42),P(A*.45,1.1),P(A,1.4),'Z'
   ].join(' ');
 }
 // Aim the displacement toward the edge on the inner bevel, fading to zero at the face.
 // The map is built only at layout/resize; all sampling uses the current rendering behind the plate.
 const stage=make('path');defs.append(stage);
 const svgMesh=CSS.supports('backdrop-filter','url(#glass-test)');
 function normalMap(w,h,path,band){
   const c=document.createElement('canvas');c.width=w;c.height=h;
   const ctx=c.getContext('2d');if(!ctx)return '';
   const im=ctx.createImageData(w,h),rgb=im.data,n=w*h;rgb.fill(128);
   for(let i=3;i<rgb.length;i+=4)rgb[i]=255;
   const distances=new Float32Array(n);distances.fill(Infinity);
   stage.setAttribute('d',path);
   const len=stage.getTotalLength();if(!len)return '';
   const reach=Math.ceil(band+2);
   for(let d=0;d<len;d+=.90){
     const p=stage.getPointAtLength(d),before=stage.getPointAtLength((d+len-1.3)%len),after=stage.getPointAtLength((d+1.3)%len);
     const dx=after.x-before.x,dy=after.y-before.y,m=Math.hypot(dx,dy)||1;
     const nx=dy/m,ny=-dx/m,xi=Math.round(p.x),yi=Math.round(p.y);
     for(let y=Math.max(0,yi-reach);y<Math.min(h,yi+reach+1);y++){
       for(let x=Math.max(0,xi-reach);x<Math.min(w,xi+reach+1);x++){
         const r=(x-p.x)*(x-p.x)+(y-p.y)*(y-p.y),i=y*w+x,k=i*4;
         if(r>=distances[i]||r>reach*reach)continue;distances[i]=r;
         const s=clamp(Math.sqrt(r)/band,0,1),curve=(1-s)*(1-s)*.90+.10;
         rgb[k]=128+nx*120*curve;rgb[k+1]=128+ny*120*curve;
       }
     }
   }
   ctx.putImageData(im,0,0);
   return c.toDataURL();
 }
 const optics=[];
 for(const [i,card] of [...root.querySelectorAll('.pane')].entries()){
   const id='plate-facet-'+i;
   const el=document.createElement('span');el.className='glass-stack';el.setAttribute('aria-hidden','true');
   el.innerHTML='<span class="glass-bevel"></span><span class="glass-face"></span><span class="glass-frost"></span>';
   const [bevel,face,frost]=el.children;
   const art=make('svg',{class:'glass-edge','aria-hidden':'true'});
   const sweep=document.createElement('span');sweep.className='glass-sweep';
   const gleam=document.createElement('span');sweep.append(gleam);
   el.append(sweep);card.querySelector('summary').prepend(el);card.querySelector('summary').append(art);
   const filter=make('filter',{id,'x':'-16%','y':'-21%',width:'132%',height:'142%','color-interpolation-filters':'sRGB'});
   const map=make('feImage',{x:0,y:0,preserveAspectRatio:'none',result:'normalField'});
   const refraction=make('feDisplacementMap',{in:'SourceGraphic',in2:'normalField',scale:21,xChannelSelector:'R',yChannelSelector:'G'});
   filter.append(map,refraction);defs.append(filter);
   const entry={card,el,face,frost,bevel,art,sweep,map,refraction,id,i,W:0,H:0};
   optics.push(entry);
 }
 function draw(o){
   const {card,el,face,frost,bevel,art,sweep,map,refraction,id,i}=o;
   // Using client rect width/height is safe: the existing transition translates only.
   const w=card.clientWidth,h=card.offsetHeight;
   if(w<30||h<30||(w===o.W&&h===o.H))return;
   o.W=w;o.H=h;
   const v=variant[i],mobile=innerWidth<601,thick=clamp(w*.027,5.8,9.8);
   const outer=outline(w,h,v),inner=outline(w,h,v,thick);
   el.style.setProperty('--plate-width',w+'px');el.style.setProperty('--plate-height',h+'px'); art.style.height=h+'px';
   // Slight overlap below the inner line keeps anti-aliased cuts free of transparent seams.
   face.style.clipPath='path("'+outline(w,h,v,thick-.55)+'")';
   frost.style.clipPath=face.style.clipPath;
   bevel.style.clipPath='path(evenodd, "'+outer+' '+inner+'")';
   sweep.style.clipPath=bevel.style.clipPath;
   const scale=mobile?13.5:21;
   if(svgMesh){
     clearTimeout(o.timer);
     // A disclosure animates layout for 380 ms. Defer the map after the first paint;
     // during this interval the real backdrop is still sampled with a fine bevel blur.
     const repaint=()=>{
       map.setAttribute('width',w);map.setAttribute('height',h);refraction.setAttribute('scale',scale);
       const png=normalMap(w,h,outer,thick*1.48);
       if(png){map.setAttribute('href',png);bevel.style.setProperty('backdrop-filter','url(#'+id+') blur(.68px)');el.dataset.refraction='svg'}
     };
     if(el.dataset.refraction!=='svg')repaint();
     else o.timer=setTimeout(repaint,120);
   }
   art.setAttribute('viewBox','0 0 '+w+' '+h);art.setAttribute('preserveAspectRatio','none');
   const glintX=Math.round(w*v.lead),glintY=h-2;
   // Tint belongs to the contour, not to the clean, separately composited type.
   art.innerHTML='<defs>'+
    '<linearGradient id="'+id+'-rim" x1="0" y1=".82" x2="1" y2=".12"><stop stop-color="#ffedc7" stop-opacity=".91"/><stop offset=".35" stop-color="#ffe0a1" stop-opacity=".59"/><stop offset=".64" stop-color="#f7fbf9" stop-opacity=".39"/><stop offset="1" stop-color="#c9e4e5" stop-opacity=".55"/></linearGradient>'+
    '<linearGradient id="'+id+'-thickness" x1="0" y1="1" x2=".62" y2="0"><stop stop-color="#bf9c68" stop-opacity=".34"/><stop offset=".24" stop-color="#ffdeab" stop-opacity=".28"/><stop offset=".56" stop-color="#adcad5" stop-opacity=".08"/><stop offset="1" stop-color="#ccdce7" stop-opacity=".22"/></linearGradient>'+
    '<linearGradient id="'+id+'-inner" x1="0" y1="1" x2=".89" y2=".15"><stop stop-color="#617d78" stop-opacity=".38"/><stop offset=".30" stop-color="#f8dec0" stop-opacity=".57"/><stop offset=".67" stop-color="#fbfcf0" stop-opacity=".08"/><stop offset="1" stop-color="#cedff3" stop-opacity=".28"/></linearGradient>'+
    '<radialGradient id="'+id+'-sun" gradientUnits="userSpaceOnUse" cx="'+glintX+'" cy="'+glintY+'" r="'+Math.round(w*.28)+'" gradientTransform="translate(0 '+fix(glintY*.88)+') scale(1 .12)"><stop stop-color="#fff9dc" stop-opacity=".93"/><stop offset=".31" stop-color="#ffe3ab" stop-opacity=".60"/><stop offset="1" stop-color="#ffcf93" stop-opacity="0"/></radialGradient>'+
    '<radialGradient id="'+id+'-side" gradientUnits="userSpaceOnUse" cx="3" cy="'+fix(h*.38)+'" r="'+fix(h*.31)+'" gradientTransform="translate(2.56 0) scale(.15 1)"><stop stop-color="#fff1c9" stop-opacity=".65"/><stop offset=".45" stop-color="#ffe0b4" stop-opacity=".33"/><stop offset="1" stop-color="#ffd29e" stop-opacity="0"/></radialGradient>'+
    '</defs>'+
    '<path d="'+outer+' '+inner+'" fill="url(#'+id+'-thickness)" class="optical-thickness" fill-rule="evenodd"/>'+
    '<path d="'+outer+'" fill="none" stroke="url(#'+id+'-rim)" stroke-width="1.22"/>'+
    '<path d="'+inner+'" fill="none" stroke="url(#'+id+'-inner)" stroke-width=".8"/>'+
    '<path d="'+outer+' '+inner+'" fill="url(#'+id+'-sun)" fill-rule="evenodd"/>'+
    '<path d="'+outer+'" fill="none" stroke="url(#'+id+'-sun)" stroke-width="1.65"/>'+
    '<path d="'+outer+' '+inner+'" fill="url(#'+id+'-side)" fill-rule="evenodd"/>';
   card.classList.add('glass-shaped');
 }
 const paint=()=>{for(const o of optics)draw(o)};
 const ro=new ResizeObserver(paint);for(const o of optics)ro.observe(o.card);
 paint();document.fonts?.ready.then(paint);
})();
