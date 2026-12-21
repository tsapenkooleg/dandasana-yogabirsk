"""Compare signed-off R2 and current standalone in Chrome, without network.
Usage: python glass-material.py R2_STANDALONE_HTML /path/to/chrome
"""
import hashlib,io,json,re,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from playwright.sync_api import sync_playwright

here=Path(__file__).resolve().parent
previous=Path(sys.argv[1]).resolve().as_uri()
current=(here.parent/'DandAsana-024.html').as_uri()
versions=[]
def screenshot(page): return Image.open(io.BytesIO(page.screenshot())).convert('RGB')
def snap(p):
 return p.evaluate("""() => ({
  transforms:[...document.querySelectorAll('.plane')].map(e=>e.style.transform),
  validity:[+document.querySelector('#room').dataset.progress, window.titleReview.snapshot().phase],
  text:document.querySelector('#s2').innerText,
  values:[...'fihab'].map(s=>+document.querySelector('#s2').style.getPropertyValue('--'+s)),
  rects:['.s2-portrait','.s2-header','.s2-intro','.s2-practice','.s2-philosophy'].map(s=>{const {x,y,width,height}=document.querySelector(s).getBoundingClientRect();return [x,y,width,height]})})""")
def open_scene(p,url,embed=False):
 if embed:
  path=Path(url.removeprefix('file://'))
  wrapper=here/'glass-frame-local.html'
  wrapper.write_text('<!doctype html><style>body{margin:0}iframe{display:block;border:0;width:100vw;height:100vh}</style><iframe src="'+path.as_uri()+'"></iframe>')
  p.goto(wrapper.as_uri());d=p.frames[1]
 else:
  p.goto(url);d=p
 d.wait_for_function("document.querySelector('#room')?.dataset.ready==='1' && window.titleReview?.snapshot().samples>0")
 d.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
 return d
def finish(d):
 d.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)")
 d.wait_for_function("document.querySelector('#s2').style.getPropertyValue('--b')==='1.00000'")
def crop(im,b,margin=1):
 x,y,w,h=b
 return im.crop((round(x+margin),round(y+margin),round(x+w-margin),round(y+h-margin)))
def luminance(c):
 c=np.asarray(c)/255; l=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
 return l@[.2126,.7152,.0722]
def arr(a):return np.asarray(a).astype(np.int16)
def checksum(im):return hashlib.sha256(im.tobytes()).hexdigest()
def style(p,css):return p.add_style_tag(content=css)
contrast_sel='.s2-kicker,.s2-intro h2,.s2-role,.s2-quote,.s2-quote em,.s2-detail small,.s2-detail small span,.s2-detail h3,.s2-detail p'
with sync_playwright() as playwright:
 b=playwright.chromium.launch(executable_path=sys.argv[2],headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for (w,h,embed) in [(1920,1080,False),(1440,900,True),(1100,900,False),(390,844,True),(320,568,False),(844,390,False)]:
  pg=b.new_page(viewport={'width':w,'height':h},offline=True,device_scale_factor=1)
  errors=[];internet=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda req:internet.append(req.url) if req.url.startswith(('http:','https:')) else None)
  before=open_scene(pg,previous,embed);old_start=screenshot(pg);finish(before);old_state=snap(before);old=screenshot(pg)
  d=open_scene(pg,current,embed);start=screenshot(pg);finish(d);st=snap(d);now=screenshot(pg)
  assert checksum(start)==checksum(old_start) and old_state==st,(w,h)
  assert checksum(crop(old,st['rects'][1]))==checksum(crop(now,st['rects'][1])),(w,h,'header changed')
  assert d.eval_on_selector('.s2-intro','e=>getComputedStyle(e).backdropFilter').startswith('blur(9px)')
  text=d.evaluate("""ss=>[...document.querySelectorAll(ss)].map(e=>{
    const r=document.createRange();r.selectNodeContents(e);
    const bs=[...r.getClientRects()].map(b=>[b.x,b.y,b.width,b.height]);
    return {text:e.innerText,color:getComputedStyle(e).color,bs};
  })""",contrast_sel)
  text_css=style(d,contrast_sel+'{color:transparent!important}')
  bg=screenshot(pg);bgm=arr(bg)
  contrast=[]
  for el in text:
   rgb=[float(c) for c in re.findall(r'[\d.]+',el['color'])][:3];fg=luminance(rgb)
   for x,y,a,z in el['bs']:
    x0=max(0,int(x));y0=max(0,int(y));x1=min(w,int(x+a+1));y1=min(h,int(y+z+1))
    baseline=bgm[y0:y1,x0:x1];update=arr(now)[y0:y1,x0:x1]
    if not baseline.size:continue
    glyph=(np.abs(update-baseline).max(2)>54)&(np.abs(update-np.array(rgb)).max(2)<36)
    # A nested italic span has different ink; identify this node's own rendered pixels.
    if not np.any(glyph):continue
    bg_lum=luminance(baseline[glyph]);cr=(np.maximum(bg_lum,fg)+.05)/(np.minimum(bg_lum,fg)+.05)
    contrast.append((el['text'],round(float(cr.min()),2)))
  # Verify the glass depends on pixels behind it and suppresses high frequency detail.
  hdr=style(d,'#room{filter:brightness(.55)}');dark=screenshot(pg);hdr.evaluate('e=>e.remove()')
  no_blur=style(d,'.s2-intro,.s2-detail{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}')
  sharp=screenshot(pg);no_blur.evaluate('e=>e.remove()')
  material=[]
  for rect in st['rects'][2:]:
   orig=crop(bg,rect,9);patch=crop(dark,rect,9);s=crop(sharp,rect,9)
   change=float(np.abs(arr(orig)-arr(patch)).mean())
   hf=lambda a:float(np.abs(arr(a)-arr(a.filter(ImageFilter.GaussianBlur(2)))).mean())
   raw=hf(s);filtered=hf(orig)
   material.append({'natural_backdrop_response_rgb':round(change,2),'high_freq_without_filter':round(raw,3),'high_freq_with_filter':round(filtered,3)})
  text_css.evaluate('e=>e.remove()')
  if w in (1920,1440,390):
   old.save(here/f'glass-{w}-before.webp',quality=88,method=4);now.save(here/f'glass-{w}-after.webp',quality=88,method=4)
  d.evaluate('window.scrollTo(0,0)');d.wait_for_function("document.querySelector('#room').dataset.progress==='0.000000' && !document.querySelector('#s2').hasAttribute('data-on')")
  assert checksum(start)==checksum(screenshot(pg)),(w,h,'reverse')
  assert not internet and not errors,(internet,errors)
  assert contrast,(w,h)
  mini=min(c for _,c in contrast)
  print((w,h,embed),mini,sorted(contrast,key=lambda x:x[1])[:4],material,flush=True)
  versions.append({'viewport':[w,h],'iframe':embed,'window_and_layout_pixel_regressions':False,
                   'contrast_min':mini,'contrast':contrast,'material':material,'internet_requests':len(internet),
                   'page_errors':errors,'reverse_pixel_match':True})
  pg.close()
 version=b.version;b.close()
(here/'glass-material.json').write_text(json.dumps({'chrome':version,'results':versions},ensure_ascii=False,indent=2))
assert all(x['contrast_min']>=4.5 and max(z['natural_backdrop_response_rgb'] for z in x['material'])>4 and any(z['high_freq_with_filter']<.7*z['high_freq_without_filter'] for z in x['material']) for x in versions)
