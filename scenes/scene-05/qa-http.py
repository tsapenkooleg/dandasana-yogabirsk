"""Exercise the same checked-in source when served over HTTP, without deployment."""
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
from threading import Thread
import sys
exe=Path(sys.argv[1]).resolve()
repo=Path(__file__).resolve().parents[2]
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(repo))) as server:
 Thread(target=server.serve_forever,daemon=True).start()
 origin=f'http://127.0.0.1:{server.server_port}'
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=str(exe),args=['--no-sandbox','--disable-dev-shm-usage'])
  page=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
  fetched=[];errors=[]
  page.on('response',lambda r:fetched.append((r.url,r.status)))
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(origin+'/scenes/scene-05/index.html')
  assert page.locator('.glass-stack[data-refraction=svg]').count()==3
  page.locator('summary').first.focus();page.keyboard.press('Space')
  assert page.locator('.pane[open]').count()==1
  page.keyboard.press('Escape');assert page.locator('.pane[open]').count()==0
  assert fetched and all(u.startswith(origin+'/') and 200<=s<400 for u,s in fetched)
  assert not errors,errors
  print(f'HTTP: {len(fetched)} successful same-origin responses; keyboard/optics OK')
  b.close()
 server.shutdown()
