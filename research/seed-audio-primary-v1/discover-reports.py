from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from html.parser import HTMLParser
import concurrent.futures,hashlib,json,re,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name/'discovery';C.mkdir(parents=True)
def fetch(ident):
    url='https://arxiv.org/abs/'+ident
    with build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'})).open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:raw=response.read()
    p=C/(ident+'.html');p.write_bytes(raw);s=raw.decode('utf8')
    version=re.search(r'<meta name="citation_arxiv_id" content="([^"]+)"',s)
    versions=re.findall(re.escape(ident)+r'v\d+',s)
    title=re.search(r'<meta name="citation_title" content="([^"]+)"',s)
    dates=re.findall(r'<meta name="citation_(?:date|online_date)" content="([^"]+)"',s)
    return {'id':ident,'title':title[1] if title else None,'version_meta':version[1] if version else None,'versions':sorted(set(versions)),
      'dates':dates,'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_credit':0}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(fetch,['2406.02430','2407.04675','2407.21646','2507.17527']))
with (D/'report-discovery.json').open('x',encoding='utf8') as f:json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rows':rows,'abstract_discovery_not_full_reading':True},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
