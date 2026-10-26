"""Cache fixed primary inputs. Acquisition confers no reading credit."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener,ProxyHandler,Request
from urllib.parse import urljoin
import datetime,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[];self.links=[];self.media=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('head','script','style'):self.skip+=1
        if self.skip:return
        if tag in ('p','div','li','h1','h2','h3','h4','br','section','article'):self.text.append('\n')
        if tag=='a' and attrs.get('href'):self.links.append(attrs['href'])
        if tag in ('img','video','source'):self.media.append({'tag':tag,**{k:v for k,v in attrs.items() if k in ['src','srcset','poster','alt','data-src']}})
    def handle_endtag(self,tag):
        if tag in ('head','script','style'):self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('p','div','li','h1','h2','h3','h4','section','article'):self.text.append('\n')
    def handle_data(self,data):
        if not self.skip:self.text.append(data)
items=[]
for name,ident in [('seedream3-v3','2504.11346v3'),('seedream4-v3','2509.20427v3'),('seededit1-v1','2411.06686v1'),('seededit3-v2','2506.05083v2')]:
    items += [('pages/'+name+'.html','https://arxiv.org/abs/'+ident,'HTML'),('papers/'+name+'.pdf','https://arxiv.org/pdf/'+ident,'PDF')]
for name,url in [
 ('visual-index','https://seed.bytedance.com/en/blog_list/visual'),
 ('seedream3-blog','https://seed.bytedance.com/en/blog/seedream-3-0-text-to-image-model-technical-report-released'),
 ('seedream3-tech','https://seed.bytedance.com/en/tech/seedream3_0'),
 ('seededit3-blog','https://seed.bytedance.com/en/blog/bytedance-released-image-editing-model-seededit-3-0-enhanced-image-consistency-and-usability-rate'),
 ('seedream4-blog','https://seed.bytedance.com/en/blog/seedream-4-0-officially-released-beyond-drawing-into-imagination'),
 ('seedream4-product','https://seed.bytedance.com/en/seedream4_0'),
 ('seedream45-product','https://seed.bytedance.com/en/seedream4_5'),
 ('seedream5lite-blog','https://seed.bytedance.com/en/blog/deeper-thinking-more-accurate-generation-introducing-seedream-5-0-lite'),
 ('seedream5pro-blog','https://seed.bytedance.com/en/blog/beyond-generation-it-understands-design-introducing-seedream-5-0-pro'),
 ('seedream5pro-product','https://seed.bytedance.com/en/seedream5_0_pro'),
 ('transparency','https://seed.bytedance.com/transparency')]:items.append(('pages/'+name+'.html',url,'HTML'))
def fetch(item):
    rel,url,kind=item;opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:
        raw=response.read();resolved=response.url;status=response.status;ctype=response.headers.get('Content-Type')
    if kind=='PDF':assert raw.startswith(b'%PDF'),rel
    outputs=[(rel,raw,kind)]
    if kind=='HTML':
        p=Page();p.feed(raw.decode('utf-8'))
        text='\n'.join(x.strip() for x in ''.join(p.text).splitlines() if x.strip())+'\n'
        outputs += [(rel.replace('.html','.txt'),text.encode('utf-8'),'derived_text'),
           (rel.replace('.html','-links.json'),(json.dumps(sorted({urljoin(resolved,x) for x in p.links}),indent=2)+'\n').encode(),'derived_links'),
           (rel.replace('.html','-media.json'),(json.dumps(p.media,ensure_ascii=False,indent=2)+'\n').encode(),'derived_media_inventory')]
    rows=[]
    for name,data,typ in outputs:
        target=C/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:f.write(data)
        rows.append({'path':target.relative_to(R).as_posix(),'requested_url':url,'url':resolved,'kind':typ,'bytes':len(data),
          'sha256':hashlib.sha256(data).hexdigest(),'http_status':status,'content_type':ctype,'reading_state_at_acquisition':'unread'})
    return rows
rows=[];failures=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    jobs={pool.submit(fetch,item):item for item in items}
    for future in concurrent.futures.as_completed(jobs):
        item=jobs[future]
        try:
            got=future.result();rows+=got
            with (D/'acquisition-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:
                for row in got:f.write(json.dumps(row,ensure_ascii=False)+'\n')
            print(item[0],got[0]['bytes'],flush=True)
        except Exception as e:
            failure={'item':item,'error':str(e)};failures.append(failure);print(json.dumps(failure),flush=True)
with (D/'acquisition.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':sorted(rows,key=lambda r:r['path']),
      'failures':failures,'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
if failures:raise SystemExit(1)
