"""Input smoke (local file entry, offline). python input.py /path/to/chrome"""
from pathlib import Path
import sys,json
from playwright.sync_api import sync_playwright
here=Path(__file__).resolve().parent;result={}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=sys.argv[1],headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for touch in (False,True):
  v={'width':390,'height':844} if touch else {'width':1280,'height':800}
  ctx=b.new_context(viewport=v,is_mobile=touch,has_touch=touch,offline=True)
  page=ctx.new_page();errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
  page.goto((here.parent/'index.html').as_uri());page.wait_for_function("window.titleReview?.snapshot().samples>0 && document.querySelector('#room').dataset.ready==='1'")
  assert page.locator('.s2-quote').text_content()=='Движение к себе. В своём ритме.'
  vps=page.evaluate('innerHeight');session=ctx.new_cdp_session(page)
  def wheel(d):
    page.mouse.wheel(0,d*vps*.55)
  def swipe(d):
    bot=vps*.80;top=vps*.25
    if d<0:bot,top=top,bot
    pt=lambda y:[{'x':v['width']*.51,'y':y}]
    session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':pt(bot)})
    for n in range(1,9):
      session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':pt(bot+(top-bot)*n/8)})
      page.wait_for_timeout(21)
    session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});page.wait_for_timeout(100)
  for d in (1,-1):
   for i in range(9):
    (swipe if touch else wheel)(d);page.wait_for_timeout(75)
   page.wait_for_timeout(1450)
   if d==1:
    assert page.eval_on_selector('#s2','e=>e.style.getPropertyValue("--b")')=='1.00000'
    assert page.evaluate('window.titleReview.snapshot().phase')=='gone'
   else: assert page.evaluate('scrollY')==0
  assert not errors,errors
  result['touch' if touch else 'wheel']={'viewport':v,'nativeInputBothDirections':True,'entry':'scenes/scene-02/index.html via file:// offline','pageErrors':errors}
  ctx.close()
 b.close()
(here/'native-input.json').write_text(json.dumps(result,indent=1));print(result)
