from pathlib import Path
import base64,re,mimetypes,sys
site=Path(__file__).resolve().parent
def uri(p):return 'data:'+mimetypes.guess_type(str(p))[0]+';base64,'+base64.b64encode(p.read_bytes()).decode()
def rewritecss(m):
 p=site/m[1];txt=p.read_text()
 txt=re.sub(r'url\(["\']?((?:art/|scenes/)[^)"\']+)["\']?\)',lambda z:'url("'+uri(site/z[1])+'")',txt)
 return '<style>'+txt+'</style>'
text=(site/'index.html').read_text(encoding='utf-8')
out=re.sub(r'<link rel="stylesheet" href="([^"]+)">',rewritecss,text)
out=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(site/m[1]).read_text().replace('</script','<\\/script')+'</script>',out)
out=re.sub(r'(<img\b[^>]*?\bsrc=")(?!data:)([^"]+)"',lambda m:m[1]+uri(site/m[2])+'"',out)
# Isolated scenery-only SVG sampling for scene 04; no external dependency offline.
out=re.sub(r'(<image class="free-scenery" href=")([^"]+)"',lambda m:m[1]+uri(site/m[2])+'"',out)
Path(sys.argv[1] if len(sys.argv)>1 else 'DandAsana-029.html').write_text(out,encoding='utf-8')
print('built',len(out))

