from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener,ProxyHandler
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name/'pages'
url='https://docs.pytorch.org/docs/stable/fsdp.html';op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
with op.open(url,timeout=45) as response:raw=response.read();resolved=response.url;status=response.status
class Text(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ['script','style','head']:self.skip+=1
        if not self.skip and tag in ['p','li','dd','dt','h1','h2','h3','div']:self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ['script','style','head']:self.skip=max(self.skip-1,0)
        if not self.skip and tag in ['p','li','dd','dt','h1','h2','h3','div']:self.parts.append('\n')
    def handle_data(self,s):
        if not self.skip:self.parts.append(s)
p=Text();p.feed(raw.decode());txt='\n'.join(x.strip() for x in ''.join(p.parts).splitlines() if x.strip())+'\n'
rows=[]
for ext,data in [('html',raw),('txt',txt.encode())]:
    path=C/('pytorch-fsdp.'+ext)
    with path.open('xb') as f:f.write(data)
    rows.append({'path':path.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'url':resolved,'http_status':status})
lines=txt.splitlines();matches=[{'line':i+1,'text':s} for i,s in enumerate(lines) if 'within a node' in s or 'inter-node' in s or 'intra-node' in s]
out={'files':rows,'selected_matches':matches,'scope':'Only selected HYBRID_SHARD default grouping clauses checked, not full documentation read.','source_code_run':False}
with (D/'fsdp-doc-evidence.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(matches,ensure_ascii=False))
