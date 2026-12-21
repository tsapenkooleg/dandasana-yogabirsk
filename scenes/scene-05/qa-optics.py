"""Verify the optical layer in Chrome against the same scene with plain blur."""
from io import BytesIO
from pathlib import Path
import sys,json
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]).resolve();exe=Path(sys.argv[2]).resolve()
def pixels(a,b,m):
 d=ImageChops.difference(Image.open(BytesIO(a)).convert('RGB').crop(m),Image.open(BytesIO(b)).convert('RGB').crop(m))
 return sum(1 for px in d.getdata() if max(px)>4)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(exe),args=['--disable-dev-shm-usage','--no-sandbox'])
 page=b.new_page(viewport={'width':1440,'height':900},offline=True)
 page.add_init_script("""window.entrances=[];document.addEventListener('animationstart',e=>{if(e.target.matches('.pane,.glass-sweep>span'))window.entrances.push(e.animationName)},true)""")
 page.goto((out/'DandAsana-028.html').as_uri());page.wait_for_timeout(850)
 assert sorted(page.evaluate('entrances'))==['back-in','chair-in','child-in']
 states=page.locator('.glass-stack').evaluate_all("xs=>xs.map(x=>x.dataset.refraction)")
 assert states==['svg','svg','svg'],states
 style=page.locator('.glass-bevel').evaluate_all("xs=>xs.map(x=>getComputedStyle(x).backdropFilter)")
 assert all('url(' in s for s in style)
 before=page.screenshot();(out/'private-1440.png').write_bytes(before)
 center=page.locator('.pane').nth(1).bounding_box()
 x,y,w,h=map(round,[center[key] for key in ('x','y','width','height')])
 clear=(x+75,y+30,x+w-85,y+100);base=(x+18,y+h-12,x+w-18,y+h+1);side=(x+w-13,y+40,x+w+1,y+h-17)
 page.evaluate("""document.querySelectorAll('.glass-bevel').forEach(e=>e.style.backdropFilter='blur(.68px)')""")
 page.wait_for_timeout(90);plain=page.screenshot()
 shift=pixels(before,plain,base)+pixels(before,plain,side);intact=pixels(before,plain,clear)
 assert shift>20,shift
 assert intact==0,intact
 page.evaluate("document.querySelectorAll('.glass-bevel').forEach((e,i)=>e.style.backdropFilter='url(#plate-facet-'+i+') blur(.68px)')")
 page.locator('summary').nth(1).hover(position={'x':24,'y':68})
 page.wait_for_timeout(800)
 assert page.evaluate("entrances.filter(x=>x==='edge-sweep').length")==1
 page.wait_for_timeout(800)
 assert page.evaluate("entrances.filter(x=>x==='edge-sweep').length")==1
 page.mouse.move(8,8);page.wait_for_timeout(300)
 box=page.locator('.pane').nth(1);closed=box.bounding_box()['height'];page.evaluate("document.querySelectorAll('.pane')[1].open=true")
 page.wait_for_timeout(120);mid=box.bounding_box()['height'];page.wait_for_timeout(430);open_height=box.bounding_box()['height']
 assert closed+2<mid<open_height-2,(closed,mid,open_height)
 page.emulate_media(reduced_motion='reduce');page.reload();page.wait_for_timeout(880)
 assert page.evaluate('entrances')==[]
 report={'per_card_motion':['chair-in','back-in','child-in'],'edge_sweep_count_while_hovering':1,'center_card_height_px':[closed,mid,open_height],'edge_pixels_visibly_shifted_vs_blur':shift,'face_pixels_modified_vs_blur':intact,'reduced_motion_animation_events':0}
 (out/'QA-028-Optics.json').write_text(json.dumps(report,indent=2)+'\n')
 print(report)
 b.close()
