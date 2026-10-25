from pathlib import Path
import json,hashlib,urllib.request,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;base='http://127.0.0.1:4218/llm-from-zero';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));rows=[];anchors=[]
def get(url):
 with opener.open(url,timeout=40) as response:assert response.status==200;return response.read()
for slug in ['models/seed-oss','papers/seed-oss','labs/two-counter']:
 text=get(base+'/zh-cn/'+slug).decode('utf8');assert '<h1' in text and 'Seed' in text
 rows.append({'slug':slug,'bytes':len(text.encode())})
 md=(R/'docs/zh-cn'/(slug+'.md')).read_text(encoding='utf8')
 for link in re.findall(r'\]\(([^)]+)\)',md):
  if link.startswith('/zh-cn/') and '#' in link:
   path,anchor=link.split('#',1);target=get(base+path).decode('utf8');assert 'id="'+anchor+'"' in target,link;anchors.append(link)
assets=json.loads((D/'evidence-build.json').read_bytes())['assets']
for name,row in assets.items():assert hashlib.sha256(get(base+'/labs/158-two-counter/'+name)).hexdigest()==row['sha256'],name
out={'passed':True,'pages':rows,'assets_verified':len(assets),'cross_page_anchors':anchors}
(D/'served-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(out,ensure_ascii=False))
