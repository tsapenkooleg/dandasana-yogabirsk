"""Exercise the layered and R3 visual fallbacks in Chrome. Pass the Chrome executable."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
demo=(Path(__file__).resolve().parent.parent/'DandAsana-024.html').as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=sys.argv[1],headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for fallback in ('displacement','path'):
  page=b.new_page(viewport={'width':390,'height':844},offline=True)
  page.add_init_script("""const old=CSS.supports.bind(CSS);
   CSS.supports=(p,v)=>p===%s && typeof v==='string' && v.startsWith(%s)?false:old(p,v);""" %
   (repr('backdrop-filter' if fallback=='displacement' else 'clip-path'),repr('url' if fallback=='displacement' else 'path')))
  page.goto(demo)
  page.wait_for_function("document.querySelector('#room')?.dataset.ready==='1' && window.titleReview?.snapshot().samples>0")
  page.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)")
  page.wait_for_function("document.querySelector('#s2').style.getPropertyValue('--b')==='1.00000'")
  assert page.locator('.s2-faceted').count()==(3 if fallback=='displacement' else 0)
  assert page.locator('[data-refraction=svg]').count()==0
  print(fallback,'visible',page.locator('#ramilya-name').inner_text())
  page.close()
 b.close()
