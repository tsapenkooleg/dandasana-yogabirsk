"""Build a self-contained offline demo. No dependencies beyond Python 3."""
from pathlib import Path
import base64,re,argparse,mimetypes
p=argparse.ArgumentParser();p.add_argument('output',type=Path)
for k in ('hero','hall','cup','final'):p.add_argument('--'+k,type=Path,help='Already approved, private image for offline export only')
args=p.parse_args(); here=Path(__file__).resolve().parent
def uri(path):
 return 'data:'+(mimetypes.guess_type(str(path))[0] or 'application/octet-stream')+';base64,'+base64.b64encode(path.read_bytes()).decode()
text=(here/'index.html').read_text()
for name in ('glass.js','album.js'):text=text.replace('<script src="'+name+'"></script>','<script>'+(here/name).read_text()+'</script>')
text=text.replace('<link rel="stylesheet" href="album.css">','<style>'+(here/'album.css').read_text()+'</style>')
def image(m):
 tags=m.group();tag=re.search(r'data-slot="(\w+)"',tags);source=re.search(r'src="([^"]+)"',tags);custom=getattr(args,tag[1],None) if tag else None
 path=custom or (here/source[1]);tags=tags.replace(source[0],'src="'+uri(path)+'"')
 if custom:
  alts={'hero':'Иллюстрация: улыбающаяся женщина в зелёном вышитом жилете и платке, ладони у сердца','final':'Иллюстрация: та же героиня держит чашку в солнечном зале','cup':'Иллюстрация: чашка горячего чая в руках','hall':'Иллюстрация: коврик и цветущая ветка у большого солнечного окна'}
  if tag and re.search(r'alt="[^"]+"',tags):tags=re.sub(r'alt="[^"]+"','alt="'+alts[tag[1]]+'"',tags)
 return tags
text=re.sub('<img\\b[^>]*>',image,text)
args.output.write_text(text)

