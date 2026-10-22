from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urljoin
from urllib.request import Request,urlopen
import concurrent.futures,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-code-v1';old=R/'.references/minimax-m2-primary-v1'
targets=[]
for group in json.loads((R/'research/minimax-m2-primary-v1/pending-blog-media.json').read_bytes()):
 for i,entry in enumerate(group['items'],1):
  src=entry['src'];parts=urlsplit(src);url=parse_qs(parts.query).get('url',[urljoin('https://www.minimax.io',src)])[0];assert url.startswith('https://')
  targets.append({'source':group['source'],'index':i,'referenced_src':src,'url':url,'filename':group['source'].removesuffix('.html')+f'-{i:02d}'+Path(urlsplit(url).path).suffix})
def fetch(row):
 p=C/row['filename'];assert not p.exists()
 try:
  with urlopen(Request(row['url'],headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read(16*1024*1024+1);status=r.status;mime=r.headers.get('Content-Type');final=r.url
  assert len(b)<=16*1024*1024;p.write_bytes(b);return {**row,'path':p.relative_to(R).as_posix(),'status':status,'content_type':mime,'final_url':final,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state':'downloaded_not_viewed'}
 except Exception as e:return {**row,'state':'failed','error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
(D/'media-acquisition.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps([{k:v for k,v in x.items() if k in ['filename','bytes','status','error']} for x in rows],ensure_ascii=False))
