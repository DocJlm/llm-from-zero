from pathlib import Path
import hashlib,json,re,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;base='http://127.0.0.1:4219/llm-from-zero';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(url):
    with opener.open(url,timeout=40)as r:assert r.status==200;return r.read()
rows=[];anchors=[]
for slug in ['models/seed-adaptive','papers/seed-adaptive','labs/belief-query']:
    text=get(base+'/zh-cn/'+slug).decode('utf8');assert '<h1'in text
    rows.append({'slug':slug,'bytes':len(text.encode())})
    for link in re.findall(r'\]\(([^)]+)\)',(R/'docs/zh-cn'/(slug+'.md')).read_text(encoding='utf8')):
        if link.startswith('/zh-cn/')and'#'in link:
            path,anchor=link.split('#',1);assert 'id="'+anchor+'"'in get(base+path).decode('utf8');anchors.append(link)
assets=json.loads((D/'assets.json').read_bytes())['assets']
for row in assets:
    public=row['path'].removeprefix('docs/public');assert hashlib.sha256(get(base+public)).hexdigest()==row['sha256'],public
with(D/'served-check.json').open('x',encoding='utf8',newline='\n')as f:json.dump({'passed':True,'pages':rows,'assets_verified':len(assets),'cross_page_anchors':anchors},f,ensure_ascii=False,indent=2);f.write('\n')
print({'pages':3,'assets':len(assets),'anchors':len(anchors)})
