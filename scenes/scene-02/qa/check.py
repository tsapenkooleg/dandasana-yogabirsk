"""Functional / image regression QA. Usage: python check.py /path/to/chrome"""
import sys,json,threading,functools,io,socket
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent;SCENE=HERE.parent;ROOT=SCENE.parent.parent
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
host='http://127.0.0.1:'+str(server.server_port)
statejs="""() => {const ui=document.querySelector('#s2'),room=document.querySelector('#room'),im=document.querySelector('.s2-photo');return {camera:+room.dataset.progress,sand:window.titleReview.snapshot().phase,p:[...['f','i','h','a','b']].map(k=>+ui.style.getPropertyValue('--'+k)),layout:[innerWidth,document.documentElement.scrollWidth],loaded:[...document.images].every(i=>i.complete&&i.naturalWidth),photosize:[im.clientWidth,im.clientHeight],mask:getComputedStyle(im).maskImage!=='none',matrices:[...document.querySelectorAll('.plane')].map(e=>e.style.transform),cardBottom:document.querySelector('.s2-details').getBoundingClientRect().bottom}}"""
def shot(p): return Image.open(io.BytesIO(p.screenshot())).convert('RGB')
def equal(a,b): return ImageChops.difference(a,b).getbbox() is None
def seek(p,y): p.evaluate('(y)=>window.scrollTo(0,y)',y);p.wait_for_timeout(1300)
def ready(p): p.wait_for_function("document.querySelector('#room')?.dataset.ready==='1' && window.titleReview?.snapshot().samples>0");p.evaluate("() => Promise.all([...document.images].map(i=>i.decode()))")
results=[]; issues=[]; keys=['start','hold','intro','end','reverse']
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=sys.argv[1],args=['--no-sandbox','--disable-dev-shm-usage'],headless=True)
 version=b.version
 for name,w,h,reduced,offline in [('desktop',1440,900,False,False),('mobile',390,844,False,False),('reduced',390,844,True,False),('offline',1280,720,False,True),('narrow',320,568,False,False),('landscape',844,390,False,False)]:
  p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,reduced_motion='reduce' if reduced else 'no-preference',has_touch=(name in ('mobile','narrow')),is_mobile=(name in ('mobile','narrow')))
  p.on('pageerror',lambda err:issues.append(str(err)));p.on('response',lambda resp:issues.append(str(resp.status)+' '+resp.url) if resp.status>=400 else None)
  external=[];p.on('request',lambda req:external.append(req.url) if req.url.startswith('http') and (offline or not req.url.startswith(host)) else None)
  # Compare actual first screen in the original and in its external envelope.
  p.goto(host+'/scenes/scene-01/index.html');ready(p);old=shot(p)
  external.clear()
  if offline:p.context.set_offline(True)
  p.goto((SCENE/'DandAsana-024.html').as_uri() if offline else host+'/scenes/scene-02/index.html');ready(p)
  start=shot(p);firstmatch=equal(old,start)
  stop=p.evaluate("document.querySelector('#journey').offsetHeight-document.querySelector('#room').offsetHeight")
  data={};frames={};states={}
  for key,y in [('start',0),('hold',stop+.12*h),('intro',stop+.91*h),('end',stop+1.8*h),('reverse',0)]:
   seek(p,y);data[key]=p.evaluate(statejs);frames[key]=shot(p);states[key]=data[key].pop('matrices')
  static=(states['hold']==states['intro']==states['end']);reverse=equal(frames['start'],frames['reverse'])
  assert firstmatch and static and reverse,(name,firstmatch,static,reverse)
  assert data['end']['p']==[1,1,1,1,1] and data['hold']['p']==[0,0,0,0,0],(name,data)
  assert data['intro']['p'][0:2]==[1,1] and data['intro']['p'][3:]==[0,0],name
  assert data['end']['camera']==(0 if reduced else 1) and data['end']['sand']==('whole' if reduced else 'gone'),name
  assert data['end']['loaded'] and data['end']['mask'] and data['end']['layout']==[w,w] and data['end']['cardBottom']<=h,name
  rw,rh=data['end']['photosize'];assert abs(rw/rh-1087/1447)<.004
  assert not external,(name,external[:3])
  if name in ('desktop','mobile'):
   for k in keys: frames[k].save(HERE/(name+'-'+k+'.webp'),quality=83,method=4)
  if name=='desktop':
   seek(p,stop+1.81*h)
   for label,hash in [('Рамиля','ramilya'),('Практика','practice'),('Философия','philosophy')]:
    p.get_by_role('link',name=label,exact=True).click();p.wait_for_timeout(650);assert p.url.endswith('#'+hash)
   p.get_by_role('link',name='ДандАсана, в начало').click();p.wait_for_timeout(1350);assert equal(start,shot(p))
  results.append({'mode':name,'viewport':[w,h],'originalFirstPixelMatch':firstmatch,'reversePixelMatch':reverse,'cameraFrozen':static,'networkOutsideDemo':len(external),'states':data});p.close()
 b.close()
server.shutdown();assert not issues,issues
(HERE/'report.json').write_text(json.dumps({'chrome':version,'errors':issues,'results':results},ensure_ascii=False,indent=1))
print('PASS',version,[(r['mode'],r['reversePixelMatch']) for r in results])
