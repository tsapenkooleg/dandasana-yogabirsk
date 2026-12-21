"""Build the external envelope around the unchanged R4. Only scene-02 receives writes.
python scenes/scene-02/build.py [--offline]
"""
from pathlib import Path
import re,base64,mimetypes,argparse
here=Path(__file__).resolve().parent;r4=here.parent/'scene-01'
def uri(p):
    return 'data:'+mimetypes.guess_type(str(p))[0]+';base64,'+base64.b64encode(p.read_bytes()).decode()
p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');a=p.parse_args()
s=(r4/'index.html').read_text()
s=s.replace('ДандАсана · Этюд погружения R3','ДандАсана · Знакомство с Рамилей')
s=re.sub(r'\b(src|href)="(?!data:)([^"]+)"',r'\1="../scene-01/\2"',s)
s=s.replace('<main id="journey"','<link rel="stylesheet" href="scene.css">\n<main id="journey"')
s=s.replace('</main>','</main>\n'+(here/'shell.html').read_text())
s=s.replace('</html>','<script src="scene.js"></script>\n<script src="glass.js"></script>\n</html>')
if a.offline:
    def css(m):
        path=here/m[1];t=path.read_text();t=re.sub(r'url\("([^"]+)"\)',lambda m:'url("'+uri(path.parent/m[1])+'")',t);return '<style>'+t+'</style>'
    s=re.sub(r'<link rel="stylesheet" href="([^"]+)">',css,s)
    s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(here/m[1]).read_text().replace('</script','<\\/script')+'</script>',s)
    s=re.sub(r'src="(?!data:)([^"]+)"',lambda m:'src="'+uri(here/m[1])+'"',s)
(here/('DandAsana-024.html' if a.offline else 'index.html')).write_text(s)
