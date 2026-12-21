/* Scene 01 / R3. Projective textured stage, all surfaces seen by one camera.
   Y points down. Floor Y=1.38; original camera at 0; no interpolated 2D zooms. */
(() => {
 'use strict';
 const W=1672,H=941,F=1180,OX=836,OY=447,EYE=1.38;
 const room=document.querySelector('#room'),journey=document.querySelector('#journey'),
       stage=document.querySelector('#stage'),motion=matchMedia('(prefers-reduced-motion:reduce)');
 const ray=([u,v])=>[(u-OX)/F,(v-OY)/F,1];
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 const times=(r,s)=>r.map(x=>x*s);
 const pointOn=(plane,uv)=>{const r=ray(uv);return times(r,plane.d/dot(r,plane.n))};
 const plane=(n,d)=>({n,d});const floor=plane([0,1,0],EYE);
 // Sill-to-floor contact modeled from these two pixel witnesses under the bottom sill.
 const sill=[[220,656],[1530,647]], [L,R]=sill.map(uv=>pointOn(floor,uv));
 const wallN=[-(R[2]-L[2])/(R[0]-L[0]),0,1],wall=plane(wallN,dot(L,wallN));
 const supports={lantern:[151,716],plant:[299,693],bowl:[438,699],block:[1174,729],cloth:[1312,761]};
 const N={lantern:[.06,0,1],plant:[.02,0,1],bowl:[.085,0,1],block:[-.12,0,1],cloth:[.10,0,1]};
 const atlas={
   panorama:plane([0,0,1],36),floor,window:wall,
   curtain:wall,mat:floor,shadows:floor,
   canopy:plane([.035,0,1],3.30),branch:plane([.045,0,1],2.89),
   lowLeaves:plane([-.12,0,1],2.72)
 };
 for(const id of Object.keys(supports))atlas[id]=plane(N[id],dot(pointOn(floor,supports[id]),N[id]));
 const layers=Array.from(stage.querySelectorAll('.plane')).map(el=>({el,id:el.dataset.plane,plane:atlas[el.dataset.plane]}));
 let scale=1,tx=0,ty=0,phone=false,live=true,layoutRAF=0,frame=0,last=-1,p=0,goal=0,lastTime=0;
 const clamp=x=>Math.max(0,Math.min(1,x));
 function place(){
  const w=room.clientWidth,h=room.clientHeight;
  phone=w/h<.74;
  // 28-px edge reserve in native coordinates on very wide screens; tall shots crop deeper naturally.
  scale=Math.max(w/(W-44),h/(H-20));
  const crop=(parseFloat(getComputedStyle(room).getPropertyValue('--crop'))||50)*.01;
  tx=(w-W*scale)*crop;ty=(h-H*scale)*.5;
  stage.style.transform='translate('+tx.toFixed(4)+'px,'+ty.toFixed(4)+'px) scale('+scale.toFixed(8)+')';
 }
 function camera(v){
  const q=v*(1.34-.34*v),k=phone?.66:1;
  const C=[k*(.41*q+.037*Math.sin(Math.PI*q)),k*(-.016*q),k*.51*q];
  const pitch=-k*.005*q,yaw=k*.0016*Math.sin(Math.PI*q);
  return {C,c:Math.cos(pitch),s:Math.sin(pitch),cy:Math.cos(yaw),sy:Math.sin(yaw)};
 }
 function homogeneous(P,c){
  const x0=P[0]*c.cy-P[2]*c.sy,z0=P[0]*c.sy+P[2]*c.cy;
  const x=x0,y=P[1]*c.c-z0*c.s,z=P[1]*c.s+z0*c.c;
  return [F*x+OX*z,F*y+OY*z,z];
 }
 function Hproj(S,uv,c){
  const r=ray(uv),nr=dot(S.n,r); // plane ray intersection, denominators cancel in homogeneous projection
  return homogeneous(r.map((v,i)=>S.d*v-c.C[i]*nr),c);
 }
 function cssMat(S,c){
  const a=Hproj(S,[0,0],c),b=Hproj(S,[1,0],c),d=Hproj(S,[0,1],c),z=a[2];
  return [ (b[0]-a[0])/z,(b[1]-a[1])/z,0,(b[2]-a[2])/z,
           (d[0]-a[0])/z,(d[1]-a[1])/z,0,(d[2]-a[2])/z,
           0,0,1,0,a[0]/z,a[1]/z,0,1 ];
 }
 function screen(S,uv,c,stageUnits=false){
  const q=Hproj(S,uv,c);return stageUnits?[q[0]/q[2],q[1]/q[2]]:[tx+q[0]/q[2]*scale,ty+q[1]/q[2]*scale];
 }
 function paint(){
  if(last===p)return;last=p;const c=camera(p);
  for(const {el,plane:P} of layers)el.style.transform=p===0?'none':'matrix3d('+cssMat(P,c).map(d=>d.toFixed(10)).join(',')+')';
  room.dataset.progress=p.toFixed(6);
 }
 function target(){
  return motion.matches?0:clamp((window.scrollY-journey.offsetTop)/Math.max(1,journey.offsetHeight-room.offsetHeight));
 }
 function tick(t){
  frame=0;if(!live||document.hidden)return;
  const dt=lastTime?Math.min(64,Math.max(1,t-lastTime)):16;lastTime=t;
  p=motion.matches?0:p+(goal-p)*(1-Math.exp(-dt/90));
  if(Math.abs(p-goal)<.00015)p=goal;
  paint();if(p!==goal)frame=requestAnimationFrame(tick);else lastTime=0;
 }
 function retarget(){goal=target();if(!frame&&p!==goal)frame=requestAnimationFrame(tick)}
 function relayout(){
  layoutRAF=0;place();goal=target();p=goal;last=-1;paint();
 }
 function queueLayout(){if(!layoutRAF)layoutRAF=requestAnimationFrame(relayout)}
 function updateMotion(){
  document.documentElement.classList.toggle('motion',!motion.matches);
  if(frame){cancelAnimationFrame(frame);frame=0}lastTime=0;relayout();
 }
 const ro=new ResizeObserver(queueLayout);ro.observe(room);
 window.addEventListener('scroll',retarget,{passive:true});window.addEventListener('pageshow',queueLayout);
 document.addEventListener('visibilitychange',queueLayout);motion.addEventListener('change',updateMotion);
 updateMotion();
 Promise.all(Array.from(stage.querySelectorAll('img')).map(img=>img.decode())).then(()=>{
   if(live){relayout();room.dataset.ready='1'}
 }).catch(()=>{document.documentElement.classList.remove('motion');relayout()});
 window.addEventListener('pagehide',e=>{if(!e.persisted){live=false;ro.disconnect();cancelAnimationFrame(frame);cancelAnimationFrame(layoutRAF);
   window.removeEventListener('scroll',retarget);window.removeEventListener('pageshow',queueLayout);
   document.removeEventListener('visibilitychange',queueLayout);motion.removeEventListener('change',updateMotion)}});
 // Read-only QA witnesses, not an alternate rendering path or control.
 Object.defineProperty(window,'sceneGeometry',{value:Object.freeze({
  sample(v,layer,uv,stageUnits=false){return screen(atlas[layer],uv,camera(clamp(v)),stageUnits)},
  occlusionLayers:layers.map(x=>x.id),supports,sill,
  measure(v=p){
   const c=camera(clamp(v));return {p:v,zoom:scale,viewport:[room.clientWidth,room.clientHeight],
    anchors:Object.fromEntries(Object.entries(supports).map(([id,uv])=>[id,{prop:screen(atlas[id],uv,c),ground:screen(floor,uv,c),depth:pointOn(floor,uv)[2]}])),
    sill:sill.map(uv=>[screen(wall,uv,c),screen(floor,uv,c)]),
    windows:[[521,130],[1309,541]].map(uv=>screen(wall,uv,c)),
    church:[[1440,499],[1440,544]].map(uv=>screen(atlas.panorama,uv,c)),
    floor:[[721,685],[721,911],[946,685],[946,911]].map(uv=>screen(floor,uv,c)),
    leaves:[[521,148],[457,858]].map((uv,i)=>screen(i?atlas.lowLeaves:atlas.canopy,uv,c))};
  }
 })});
})();
