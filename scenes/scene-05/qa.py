from pathlib import Path
import sys,json,subprocess,hashlib
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFont,ImageOps
root=Path(__file__).resolve().parent;out=Path(sys.argv[1]).resolve();priv=out/'DandAsana-028.html'
exe=Path(sys.argv[2]).resolve()
files={'public':root/'index.html','private':priv}
stats={'browser':subprocess.check_output([str(exe),'--version']).decode().strip(),'errors':[],'network':[],'checks':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=str(exe),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for (mode,(w,h)) in [('private',(1440,900)),('private',(1920,1080)),('private',(390,844)),('private',(320,568)),('private',(844,390)),('public',(1440,900)),('public',(390,844))]:
  context=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,offline=True,has_touch=w<=640,is_mobile=w<=640)
  p=context.new_page();p.on('pageerror',lambda e: stats['errors'].append(str(e)));p.on('request',lambda r:stats['network'].append(r.url) if r.url.startswith(('http:','https:')) else None)
  p.goto(files[mode].as_uri(),wait_until='load')
  p.wait_for_function("Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)")
  p.wait_for_timeout(780)
  check={'file':mode,'size':[w,h]}
  p.screenshot(path=out/f'{mode}-{w}.png')
  check['overflow']=p.evaluate('document.documentElement.scrollWidth - innerWidth')
  assert check['overflow']==0,check
  if w<=640:
   check['single_col']=p.locator('summary').first.bounding_box()['width'] >= w-48 and p.locator('summary').nth(1).bounding_box()['y']>p.locator('summary').first.bounding_box()['y']+100
   assert check['single_col'],check
  check['text_fits']=p.locator('.label').evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)")
  assert check['text_fits'],check
  check['summaries']=p.locator('summary').count();assert check['summaries']==3
  for i in range(3):
   r=p.locator('summary').nth(i);r.focus();r.press('Enter');p.wait_for_timeout(380)
   assert p.locator('details[open]').count()==1
   d=p.locator('details[open]');assert d.locator('.book button').is_disabled() and d.locator('.phone').get_attribute('href')=='tel:+79872457018'
   assert d.locator('.inside').is_visible()
   if i==1 and w in (1440,390) and mode=='private':
    if w==1440:p.evaluate('window.scrollTo(0,0)')
    else:d.scroll_into_view_if_needed()
    p.screenshot(path=out/f'open-{w}.png')
   r.press('Escape');assert p.locator('details[open]').count()==0
  check['keyboard']='3 opened, MAX pending, phone verified, Escape closed'
  p.locator('.replay').click();p.wait_for_timeout(150);assert p.evaluate('scrollY') < 5
  def mix():return p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--return')")
  check['entry0']=mix();assert float(check['entry0'])==0
  if w==1440 and mode=='private':first=p.screenshot(path=out/'entry.png')
  p.evaluate("scrollTo(0,document.querySelector('.approach').offsetHeight * .47)");p.wait_for_timeout(80);check['mid']=mix();assert 0<float(check['mid'])<1
  p.evaluate("scrollTo(0,document.querySelector('.approach').offsetHeight)");p.wait_for_timeout(80);assert float(mix())==1
  p.evaluate("scrollTo(0,0)");p.wait_for_timeout(100);assert float(mix())==0
  if w==1440 and mode=='private':check['return_pixel_exact']=hashlib.sha256(first).digest()==hashlib.sha256(p.screenshot()).digest();assert check['return_pixel_exact']
  p.emulate_media(reduced_motion='reduce');p.evaluate("scrollTo(0,document.querySelector('.approach').offsetHeight * .35)");p.wait_for_timeout(100);assert float(mix()) in (0,1);check['reduced_motion']=True
  if w<=390 and mode=='private':
   p.emulate_media(reduced_motion='no-preference');p.locator('.approach a').tap();p.wait_for_timeout(900);p.locator('summary').nth(1).tap();assert p.locator('details').nth(1).get_attribute('open') is not None;check['touch']=True
  stats['checks'].append(check);context.close()
 b.close()
assert not stats['errors'] and not stats['network'],stats
(out/'QA-028.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def t(draw,at,s,n=19):draw.text(at,s,font=ImageFont.truetype(font,n),fill='#26392d')
sheet=Image.new('RGB',(1500,1308),'#efecdf');draw=ImageDraw.Draw(sheet);t(draw,(35,24),'ДандАсана  /  05    Практика',34);t(draw,(37,78),'Три направления и раскрытие полотна · автономное демо для художественной приёмки',19)
for pic,xy,dim,title in [('private-1440.png',(32,151),(935,585),'01     В зале'),('open-1440.png',(32,767),(800,500),'02     Полотно раскрыто'),('private-390.png',(995,151),(265,574),'03     Телефон'),('open-390.png',(1010,766),(222,480),'04     Раскрытие')]:
 im=Image.open(out/pic).convert('RGB');im.thumbnail(dim);sheet.paste(im,xy);t(draw,(xy[0],xy[1]-27),title,17)
sheet.save(out/'DandAsana-028-Frames.jpg',quality=88,optimize=True)
print(json.dumps(stats,ensure_ascii=False))
