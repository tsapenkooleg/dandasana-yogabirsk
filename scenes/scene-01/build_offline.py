"""Run: python build_offline.py [output.html]. No dependencies or remote requests."""
from pathlib import Path
import base64, mimetypes, re, sys
root=Path(__file__).resolve().parent
s=(root/'index.html').read_text(encoding='utf-8')
def embed(match):
    p=root/match.group(1)
    return 'src="data:'+mimetypes.guess_type(str(p))[0]+';base64,'+base64.b64encode(p.read_bytes()).decode()+'"'
s=re.sub(r'src="(assets/[^"]+)"',embed,s)
for style in re.findall(r'<link rel="stylesheet" href="([^"]+)">',s):
    s=s.replace('<link rel="stylesheet" href="'+style+'">','<style>'+(root/style).read_text(encoding='utf-8')+'</style>')
for name in re.findall(r'<script src="([^"]+)"></script>',s):
    src=(root/name).read_text(encoding='utf-8').replace('</script','<\\/script')
    s=s.replace('<script src="'+name+'"></script>','<script>'+src+'</script>')
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Dandasana-01.html'
out.write_text(s,encoding='utf-8')
