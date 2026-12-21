"""Offline entry QA; optional playwright/Pillow (not required for viewing)."""
from pathlib import Path
import json,sys,subprocess
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFont,ImageChops
out=Path(sys.argv[1]).resolve(); priv=Path(sys.argv[2]).resolve(); public=Path(sys.argv[3]).resolve();exe=sys.argv[4]
out.mkdir(parents=True,exist_ok=True)
report=dict(browser=subprocess.check_output([exe,'--version'],text=True).strip(),tests=[],errors=[],network=[])
with sync_playwright() as w:
 browser=w.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for name,ww,hh,reduce in [('private',1440,900,False),('private',390,844,False),('private',320,568,True),('private',844,390,True),('public',1440,900,False),('public',390,844,False)]:
  ctx=browser.new_context(viewport={'width':ww,'height':hh},offline=True,reduced_motion='reduce' if reduce else 'no-preference',device_scale_factor=1,has_touch=ww<=640,is_mobile=ww<=640)
  p=ctx.new_page(); p.on('pageerror',lambda e:report['errors'].append(str(e)));p.on('request',lambda r:report['network'].append(r.url) if r.url.startswith(('http:','https:')) else None)
  url=(priv if name=='private' else public).as_uri();p.goto(url,wait_until='load');p.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
  p.wait_for_timeout(150)
  detail={'view':name,'px':[ww,hh],'reduced':reduce,'frames':[]};report['tests'].append(detail)
  assert p.get_by_role('heading',level=1).count()==1
  assert p.get_by_role('button',name='Записаться на занятие').is_disabled()
  assert p.locator('.disclose').count()==4
  check=p.evaluate("()=>({off:document.documentElement.scrollWidth-innerWidth, externalLinks:[...document.links].filter(l=>!l.getAttribute('href').startsWith('#')).length, slots:document.querySelectorAll('[data-slot]').length,glass:document.querySelectorAll('.glass-shaped').length, bad:[...document.querySelectorAll('h1,h2,h3,.disclose,.deck,figcaption')].filter(x=>x.scrollWidth>x.clientWidth+1).map(e=>e.textContent)})")
  detail.update(check);assert check['off']==0 and not check['externalLinks'] and check['slots']==5 and check['glass']==3 and not check['bad'],detail
  if reduce: assert p.evaluate("getComputedStyle(document.querySelector('.crop-photo')).animationName")=='none'
  if ww==1440 or ww==390:
   p.screenshot(path=out/f'{name}-{ww}-cover.png')
  for sec in ['start','movement','pause','family','tea','final']:
   p.locator('#'+sec).evaluate("el=>el.scrollIntoView({block:'start',behavior:'instant'})");p.wait_for_timeout(65)
   y=p.evaluate('scrollY');detail['frames'].append([sec,round(y)])
   if name=='private' and ww in [1440,390] and sec in ['tea','final','start','pause','family','movement']:p.screenshot(path=out/f'{name}-{ww}-{sec}.png')
   assert abs(p.locator('#'+sec).bounding_box()['y'])<hh,sec
  for sec in ['tea','family','pause','movement','start']:
   p.locator('#'+sec).evaluate("el=>el.scrollIntoView({block:'start',behavior:'instant'})")
  p.keyboard.press('Control+Home');p.evaluate("window.scrollTo({top:0,behavior:'instant'})");p.wait_for_timeout(110);assert p.evaluate('scrollY')==0
  if ww in (1440,390):
   p.screenshot(path=out/f'{name}-{ww}-returned.png')
   diff=ImageChops.difference(Image.open(out/f'{name}-{ww}-cover.png'),Image.open(out/f'{name}-{ww}-returned.png')).getbbox();detail['return_frame_identical']=diff is None;assert diff is None,diff
  p.locator('.open').focus();p.keyboard.press('Enter');assert p.evaluate("location.hash")=='#start'
  p.locator("nav a[href='#final']").focus();p.keyboard.press('Enter');assert p.evaluate("location.hash")=='#final'
  p.locator("footer a").focus();p.keyboard.press('Enter');p.wait_for_function("location.hash==='#top' && scrollY<=1",timeout=3000)
  ctx.close()
 browser.close()
assert not report['errors'] and not report['network'],report
(out/'QA-027.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(report['browser'],len(report['tests']),'layouts OK; errors=',report['errors'])

