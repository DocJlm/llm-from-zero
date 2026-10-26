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
items=[('audio-index', 'https://seed.bytedance.com/en/blog_list/audio'), ('seed-audio-product', 'https://seed.bytedance.com/en/seedaudio1_0'), ('seed-realtime-product', 'https://seed.bytedance.com/en/seedrealtime'), ('seeduplex-product', 'https://seed.bytedance.com/en/seeduplex'), ('liveinterpret-product', 'https://seed.bytedance.com/en/seed_liveinterpret'), ('seed-audio-blog', 'https://seed.bytedance.com/en/blog/from-speech-to-audio-creation-introducing-the-seed-audio-1-0-audio-creation-model'), ('seed-realtime-blog', 'https://seed.bytedance.com/en/blog/seedrealtime-audio-visual-full-duplex-llm-released-toward-omni-modal-natural-interaction'), ('seeduplex-blog', 'https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction'), ('liveinterpret-blog', 'https://seed.bytedance.com/en/blog/seed-liveinterpret-2-0-released-an-end-to-end-simultaneous-interpretation-model-featuring-ultra-high-accuracy-close-to-human-interpreters-low-latency-of-3-seconds-and-real-time-voice-cloning')]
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
