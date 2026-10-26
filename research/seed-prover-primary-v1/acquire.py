from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,quote
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-prover-primary-v1'
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));records=[]
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[];self.links=[];self.images=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('head','script','style'):self.skip+=1
        if self.skip:return
        a=dict(attrs)
        if tag in ('h1','h2','h3','h4','p','li','div','br','section','tr','td','th'):self.text.append('\n')
        if tag=='a' and a.get('href'):self.links.append(a['href'])
        if tag=='img':self.images.append(a)
    def handle_endtag(self,tag):
        if tag in ('head','script','style'):self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('h1','h2','h3','p','li','div','tr'):self.text.append('\n')
    def handle_data(self,data):
        if not self.skip:self.text.append(data)
def save(rel,raw,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    row={'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_state_at_acquisition':'unread'}
    records.append(row);print(rel,len(raw),flush=True)
    with (D/'acquisition-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
def fetch(rel,url,kind):
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:raw=response.read();url=response.url
    if kind=='PDF':assert raw.startswith(b'%PDF')
    save(rel,raw,url,kind)
    if kind=='HTML':
        parser=Page();parser.feed(raw.decode('utf-8'))
        text='\n'.join(x.strip() for x in ''.join(parser.text).splitlines() if x.strip())+'\n'
        save(rel.replace('.html','.txt'),text.encode('utf-8'),url,'derived_text')
        save(rel.replace('.html','-inventory.json'),(json.dumps({'links':sorted({urljoin(url,u) for u in parser.links}),'images':parser.images},ensure_ascii=False,indent=2)+'\n').encode('utf-8'),url,'derived_inventory')
    return raw
commit=json.loads(fetch('repo/head.json','https://api.github.com/repos/ByteDance-Seed/Seed-Prover/commits/main','repository_metadata'))['sha']
tree=json.loads(fetch('repo/tree.json',f'https://api.github.com/repos/ByteDance-Seed/Seed-Prover/git/trees/{commit}?recursive=1','repository_inventory'))
assert tree.get('truncated') is False
lookup={x['path']:x for x in tree['tree'] if x['type']=='blob'}
selected=['README.md','LICENSE']+[x for x in lookup if x.lower().endswith(('readme.md','lean-toolchain','lakefile.lean','lakefile.toml','lake-manifest.json')) and x not in ['README.md']]
for name in selected:
    raw=fetch('repo/'+name,f'https://raw.githubusercontent.com/ByteDance-Seed/Seed-Prover/{commit}/'+quote(name,safe='/'),'repository_file')
    actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert actual==lookup[name]['sha']
items=[('papers/seed-prover-v2.pdf','https://arxiv.org/pdf/2507.23726v2','PDF'),
 ('papers/seed-prover15-v1.pdf','https://arxiv.org/pdf/2512.17260v1','PDF'),
 ('pages/prover-arxiv.html','https://arxiv.org/abs/2507.23726v2','HTML'),
 ('pages/prover15-arxiv.html','https://arxiv.org/abs/2512.17260v1','HTML'),
 ('pages/prover-imo.html','https://seed.bytedance.com/en/blog/bytedance-seed-prover-achieves-silver-medal-score-in-imo-2025','HTML'),
 ('pages/prover15-en.html','https://seed.bytedance.com/en/blog/seed-prover-1-5-advanced-mathematical-reasoning-through-a-novel-agentic-architecture','HTML'),
 ('pages/prover15-zh.html','https://seed.bytedance.com/zh/blog/seed-prover-1-5-advanced-mathematical-reasoning-through-a-novel-agentic-architecture','HTML')]
for args in items:fetch(*args)
with (D/'acquisition.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'repository_commit':commit,'repository_files_selected':selected,'files':records,'full_reading_credit':0,'source_code_executed':False,
 'weights_downloaded':False},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'repository_commit':commit,'records':len(records),'repo_text_files':len(selected),'read_credit':0}))
