"""Build a self-contained offline copy. Private moodboard crops never written to the checkout."""
from pathlib import Path
import argparse,base64,io,re
here=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);ap.add_argument('--reference',type=Path);a=ap.parse_args()
if a.reference and (a.out.resolve().is_relative_to(here.parents[1]) or not a.reference.is_file()):ap.error('private artwork requires a local reference and destination outside repository')
def uri(m,b):return 'data:'+m+';base64,'+base64.b64encode(b).decode('ascii')
s=(here/'index.html').read_text();css=(here/'scene.css').read_text()
for path in ('../scene-01/assets/r3/still.webp','art/view.webp'):
 css=css.replace(path,uri('image/webp',(here/path).read_bytes()))
s=s.replace('<link rel="stylesheet" href="refinement.css">','<style>'+(here/'refinement.css').read_text()+'</style>').replace('<script src="optics.js"></script>','<script>'+(here/'optics.js').read_text()+'</script>')
s=s.replace('<link rel="stylesheet" href="scene.css">','<style>'+css+'</style>').replace('<script src="scene.js"></script>','<script>'+(here/'scene.js').read_text()+'</script>')
boxes=((82,325,568,650),(610,323,1081,648),(1123,327,1595,650))
if a.reference:
 from PIL import Image
 im=Image.open(a.reference)
 if im.size!=(1672,941):raise ValueError(f'Expected approved 1672×941 mockup, got {im.size}')
for k,box in zip(('chair','back','child'),boxes):
 asset='art/'+k+'.svg'
 if a.reference:
  buf=io.BytesIO();im.crop(box).convert('RGB').save(buf,'WEBP',quality=92,method=6);tag=uri('image/webp',buf.getvalue())
 else:tag=uri('image/svg+xml',(here/asset).read_bytes())
 s=s.replace(asset,tag)
if a.reference:s=s.replace('Временные иллюстрации направлений, не фотографии студии.','Иллюстрации из утверждённого макета. Это не фотографии занятий студии.')
a.out.write_text(s,encoding='utf-8')
