"""Desktop layout regression. Run after build.py --offline.
Usage: python desktop-layout.py ORIGINAL_OFFLINE_HTML /path/to/chrome
"""
from pathlib import Path
import io,json,sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

here=Path(__file__).resolve().parent
previous=Path(sys.argv[1]).resolve().as_uri(); updated=(here.parent/'DandAsana-024.html').as_uri()
capture=lambda p: Image.open(io.BytesIO(p.screenshot())).convert('RGB')
def arr(img): return np.asarray(img).astype(np.int16)
def same(a,b): return a.tobytes()==b.tobytes()
def scene_state(p):
 return p.evaluate("""() => ({room:+document.querySelector('#room').dataset.progress,
 sand:window.titleReview.snapshot().phase,
 camera:[...document.querySelectorAll('.plane')].map(l=>l.style.transform),
 op:[...'fihab'].map(k=>+document.querySelector('#s2').style.getPropertyValue('--'+k)),
 geometry:['.s2-photo','.s2-header','.s2-copy','.s2-intro','.s2-practice','.s2-philosophy'].map(s=>{const {x,y,width,height}=document.querySelector(s).getBoundingClientRect();return [x,y,width,height]}),
 overflow:document.documentElement.scrollWidth-innerWidth})""")
def prepare(p,url):
 p.goto(url)
 p.wait_for_function("document.querySelector('#room')?.dataset.ready==='1' && window.titleReview?.snapshot().samples>0")
 p.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
 return p.evaluate("document.querySelector('#journey').offsetHeight-document.querySelector('#room').offsetHeight")
def seek(p,y,ms=1100): p.evaluate('y=>window.scrollTo(0,y)',y);p.wait_for_timeout(ms)
def stable(p):
 p.wait_for_function("document.querySelector('#s2').style.getPropertyValue('--b')==='1.00000'")
def footprint(p,base,sel):
 p.evaluate("s=>document.querySelector(s).style.setProperty('visibility','hidden','important')",sel)
 absent=arr(capture(p))
 p.evaluate("s=>document.querySelector(s).style.removeProperty('visibility')",sel)
 return (np.abs(base-absent).max(2)>10)
def inside(mask,rects):
 h,w=mask.shape;count=0
 for x,y,m,n in rects:count+=int(mask[max(0,int(y)):min(h,int(y+n)),max(0,int(x)):min(w,int(x+m))].sum())
 return count
cases=[(1920,1080,True),(1440,900,True),(1366,768,True),(1100,640,True),(1100,900,True),
       (1099,640,False),(1200,1001,False),(390,844,False),(320,568,False),(844,390,False)]
result=[];errors=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=sys.argv[2],headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 version=browser.version
 for w,h,wide in cases:
  p=browser.new_page(viewport={'width':w,'height':h},offline=True,device_scale_factor=1)
  p.on('pageerror',lambda exc:errors.append(str(exc)))
  stop=prepare(p,previous); old_start=capture(p)
  seek(p,stop+h*1.8);stable(p);old_state=scene_state(p);old_final=capture(p)
  stop=prepare(p,updated);start=capture(p)
  assert same(old_start,start)
  seek(p,stop+h*1.8);stable(p);new_final=capture(p);new_state=scene_state(p)
  assert old_state['op']==new_state['op']==[1,1,1,1,1] and old_state['room']==new_state['room']==1
  assert old_state['sand']==new_state['sand']=='gone' and old_state['camera']==new_state['camera']
  assert old_state['geometry'][:2]==new_state['geometry'][:2] and new_state['overflow']==0
  if wide:
   center=(new_state['geometry'][2][0]+new_state['geometry'][2][2]/2)/w
   assert .37<center<.46 and new_state['geometry'][2][2]<old_state['geometry'][2][2] and 0<new_state['geometry'][2][1]
   # Measure actual painted silhouette/plant, not empty parts of the image's bounding box.
   p.evaluate("document.querySelector('.s2-copy').style.visibility='hidden'")
   base=arr(capture(p))
   plant=footprint(p,base,'[data-plane=plant]');portrait=footprint(p,base,'.s2-portrait')
   p.evaluate("document.querySelector('.s2-copy').style.removeProperty('visibility')")
   removed_plant=inside(plant,old_state['geometry'][3:]); plant_intersect=inside(plant,new_state['geometry'][3:])
   # Check full width/end and an overlapping moment of the original motion path.
   portrait_intersect=inside(portrait,new_state['geometry'][3:])
   p.evaluate(f'window.scrollTo(0,{stop+h*1.47})');p.wait_for_timeout(80)
   interim=scene_state(p); live=[v for v,o in zip(interim['geometry'][3:],[interim['op'][1],*interim['op'][3:]]) if o>.10]
   during_intersect=inside(portrait,live)
   assert not plant_intersect and not portrait_intersect and not during_intersect, (w,h,plant_intersect,portrait_intersect,during_intersect)
  else:
   assert same(old_final,new_final),(w,h)
   removed_plant,plant_intersect,portrait_intersect,during_intersect=None,None,None,None
  if (w,h) in [(1920,1080),(1440,900),(1100,640),(390,844)]:
   old_final.save(here/f'revision-{w}-before.webp',quality=83);new_final.save(here/f'revision-{w}-after.webp',quality=85)
  seek(p,0);assert same(start,capture(p)),(w,h)
  print(w,h,'new layout' if wide else 'pixel-identical',plant_intersect,portrait_intersect,during_intersect,flush=True)
  result.append({'viewport':[w,h],'wide_css':wide,'uncovered_plant_pixels':removed_plant,'remaining_plant_overlap_pixels':plant_intersect,'portrait_overlap_end_pixels':portrait_intersect,'portrait_overlap_mid_reveal_pixels':during_intersect,'mobile_or_narrow_pixel_match':not wide,'return_pixel_match':True})
  p.close()
 browser.close()
assert not errors,errors
(here/'desktop-layout.json').write_text(json.dumps({'chrome':version,'page_errors':errors,'cases':result},indent=2))
