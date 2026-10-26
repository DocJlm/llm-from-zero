from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-code-primary-v1'
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
SHA='0a7e8026d77d9d9aebac6fdb55e6eb3a160446c0'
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
records=[]
def save(rel,raw,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    row={'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'status_at_acquisition':'not_read'}
    records.append(row);print(rel,len(raw),flush=True)
def fetch(rel,url,kind):
    with opener.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as response:raw=response.read();final=response.url
    if kind=='PDF':assert raw.startswith(b'%PDF')
    save(rel,raw,final,kind)
    if kind=='HTML':
        parser=Page();parser.feed(raw.decode('utf8'));txt='\n'.join(x.strip() for x in ''.join(parser.text).splitlines() if x.strip())+'\n'
        save(rel.replace('.html','.txt'),txt.encode('utf8'),final,'derived_text')
        inventory={'links':sorted({urljoin(final,u) for u in parser.links}),'images':parser.images}
        save(rel.replace('.html','-inventory.json'),(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n').encode('utf8'),final,'derived_inventory')
    return raw
items=[('papers/seed-coder-v2.pdf','https://arxiv.org/pdf/2506.03524v2','PDF'),('papers/seed-diffusion-v1.pdf','https://arxiv.org/pdf/2508.02193v1','PDF'),
('repo/Seed-Coder.pdf',f'https://raw.githubusercontent.com/ByteDance-Seed/Seed-Coder/{SHA}/Seed-Coder.pdf','PDF'),
('repo/README.md',f'https://raw.githubusercontent.com/ByteDance-Seed/Seed-Coder/{SHA}/README.md','source'),
('repo/LICENSE',f'https://raw.githubusercontent.com/ByteDance-Seed/Seed-Coder/{SHA}/LICENSE','source'),
('repo/requirements.txt',f'https://raw.githubusercontent.com/ByteDance-Seed/Seed-Coder/{SHA}/requirements.txt','source'),
('repo/tree.json',f'https://api.github.com/repos/ByteDance-Seed/Seed-Coder/git/trees/{SHA}?recursive=1','repository_inventory'),
('pages/coder-zh.html','https://seed.bytedance.com/zh/blog/seed-coder-open-sourced-llm-based-code-data-building-method-validated','HTML'),
('pages/diffusion-blog.html','https://seed.bytedance.com/en/blog/seed-research-seed-diffusion-preview-released-a-diffusion-language-model-delivering-breakthrough-2-146-tokens-s-inference-speed','HTML'),
('pages/diffusion-landing.html','https://seed.bytedance.com/en/seed_diffusion','HTML'),
('pages/coder-arxiv.html','https://arxiv.org/abs/2506.03524v2','HTML'),('pages/diffusion-arxiv.html','https://arxiv.org/abs/2508.02193v1','HTML')]
for args in items:fetch(*args)
obj={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'coder_commit':SHA,'files':records,'reading_credit_at_acquisition':0,'weights_downloaded':0,'upstream_code_executed':0}
with (D/'acquisition.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print('Acquired',len(records),'records; none automatically read.')
