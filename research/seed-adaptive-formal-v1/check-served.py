from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,re,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;base='http://127.0.0.1:4219/llm-from-zero';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(url):
    with opener.open(url,timeout=40)as r:assert r.status==200;return r.read()
class SelectDefaults(HTMLParser):
    def __init__(self):super().__init__();self.control=None;self.selected=False;self.rows={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='select':self.control=attrs.get('data-control')
        if tag=='option':
            self.selected=self.control in ['belief-interval-0','belief-interval-1','belief-interval-2']and'selected'in attrs
            if self.selected:self.rows[self.control]={'value':attrs.get('value'),'text':''}
    def handle_data(self,data):
        if self.selected:self.rows[self.control]['text']+=data
    def handle_endtag(self,tag):
        if tag=='option':self.selected=False
        if tag=='select':self.control=None
rows=[];anchors=[];defaults={}
for slug in ['models/seed-adaptive','papers/seed-adaptive','labs/belief-query']:
    text=get(base+'/zh-cn/'+slug).decode('utf8');assert '<h1'in text
    rows.append({'slug':slug,'bytes':len(text.encode())})
    if slug=='papers/seed-adaptive':
        parser=SelectDefaults();parser.feed(text);defaults=parser.rows
        assert defaults=={'belief-interval-0':{'value':'1','text':'1'},'belief-interval-1':{'value':'2','text':'2'},'belief-interval-2':{'value':'5','text':'0到2'}},defaults
    for link in re.findall(r'\]\(([^)]+)\)',(R/'docs/zh-cn'/(slug+'.md')).read_text(encoding='utf8')):
        if link.startswith('/zh-cn/')and'#'in link:
            path,anchor=link.split('#',1);assert 'id="'+anchor+'"'in get(base+path).decode('utf8');anchors.append(link)
assets=json.loads((D/'assets.json').read_bytes())['assets']
for row in assets:
    public=row['path'].removeprefix('docs/public');assert hashlib.sha256(get(base+public)).hexdigest()==row['sha256'],public
with(D/'served-check-v2.json').open('x',encoding='utf8',newline='\n')as f:json.dump({'passed':True,'pages':rows,'assets_verified':len(assets),'cross_page_anchors':anchors,'SSR_interval_selections':defaults},f,ensure_ascii=False,indent=2);f.write('\n')
print({'pages':3,'assets':len(assets),'anchors':len(anchors)})
