"""Cache official text and media references. Media are not downloaded or reviewed."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener,ProxyHandler,Request
from urllib.parse import urljoin
import concurrent.futures,datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[];self.links=[];self.media=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('head','script','style'):self.skip+=1
        if self.skip:return
        if tag in ('p','div','li','h1','h2','h3','h4','br','section','article'):self.text.append('\n')
        if tag=='a' and attrs.get('href'):self.links.append(attrs['href'])
        if tag in ('img','video','source','audio'):self.media.append({'tag':tag,**{k:v for k,v in attrs.items() if k in ['src','srcset','poster','alt','data-src']}})
    def handle_endtag(self,tag):
        if tag in ('head','script','style'):self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('p','div','li','h1','h2','h3','h4','section','article'):self.text.append('\n')
    def handle_data(self,data):
        if not self.skip:self.text.append(data)
items=[('seed3d1-blog', 'https://seed.bytedance.com/en/blog/seed3d-1-0-%E5%8F%91%E5%B8%83-%E4%B8%80%E5%BC%A0%E5%9B%BE%E7%94%9F%E6%88%90%E9%AB%98%E7%B2%BE%E5%BA%A6-3d-%E6%A8%A1%E5%9E%8B-%E7%BA%B9%E7%90%86%E7%94%9F%E6%88%90%E8%83%BD%E5%8A%9B-sota'), ('seed3d2-blog', 'https://seed.bytedance.com/en/blog/seed3d-2-0-released-higher-precision-and-greater-usability'), ('da3-blog', 'https://seed.bytedance.com/en/blog/seed-research-depth-anything-3-%E5%8D%95%E4%B8%80transformer%E6%9E%B6%E6%9E%84%E5%AE%9E%E7%8E%B0%E4%BB%BB%E6%84%8F%E8%A7%86%E8%A7%92%E7%A9%BA%E9%97%B4%E9%87%8D%E5%BB%BA'), ('da3-project', 'https://depth-anything-3.github.io/'), ('seed3d1-project', 'https://seed3d.github.io/Seed3D/'), ('seed3d2-product', 'https://seed.bytedance.com/en/seed3d_2_0'), ('seed3d2-publication', 'https://seed.bytedance.com/en/public_papers/seed3d-2-0-advancing-high-fidelity-simulation-ready-3d-content-generation')]
def fetch(item):
    name,url=item;opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:
        raw=response.read();resolved=response.url;status=response.status
    p=Page();p.feed(raw.decode('utf8'));txt='\n'.join(x.strip() for x in ''.join(p.text).splitlines() if x.strip())+'\n'
    outputs=[(name+'.html',raw,'HTML'),(name+'.txt',txt.encode(),'derived_text'),
       (name+'-links.json',(json.dumps(sorted({urljoin(resolved,x) for x in p.links}),indent=2)+'\n').encode(),'derived_links'),
       (name+'-media.json',(json.dumps(p.media,ensure_ascii=False,indent=2)+'\n').encode(),'derived_media_inventory')]
    rows=[]
    for filename,b,kind in outputs:
        path=C/'pages'/filename;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(b)
        rows.append({'path':path.relative_to(R).as_posix(),'url':resolved,'requested_url':url,'http_status':status,'kind':kind,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'reading_state_at_acquisition':'unread'})
    print(name,len(txt.splitlines()),flush=True);return rows
rows=[];failures=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    jobs={pool.submit(fetch,x):x for x in items}
    for future in concurrent.futures.as_completed(jobs):
        try:rows+=future.result()
        except Exception as e:failures.append({'item':jobs[future],'error':str(e)});print(str(e),flush=True)
with (D/'page-acquisition.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':sorted(rows,key=lambda x:x['path']),'failures':failures,'reading_credit':0,'media_downloaded':False},f,ensure_ascii=False,indent=2);f.write('\n')
if failures:raise SystemExit(1)
