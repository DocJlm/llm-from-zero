from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from html.parser import HTMLParser
from urllib.parse import urljoin
import datetime,hashlib,json,re,requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
S.mkdir();(S/'hf').mkdir()
def session():
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'};return s
def record(p,url,b,**extra):return dict(path=p.relative_to(R).as_posix(),url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),**extra)
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and a.get('href'):self.links.append(a['href'])
collections=[]
for slug in ['mistral-small-4','mistral-large-3','mistral-medium-35','mistral-large-4']:
 url='https://huggingface.co/collections/mistralai/'+slug;r=session().get(url,timeout=55);r.raise_for_status();b=r.content;p=S/(slug+'-collection.html')
 with p.open('xb') as f:f.write(b)
 parser=Links();parser.feed(b.decode('utf8'))
 names=sorted({u.strip('/').split('?')[0] for u in parser.links if re.fullmatch(r'/mistralai/[A-Za-z0-9_.-]+',u)})
 row=record(p,url,b,model_links=names,empty_message_present=b'This collection has no items.' in b,reading_scope='Only collection model links, precision notes and empty-state, not full HTML source.')
 collections.append(row);print(json.dumps({'collection':slug,'model_links':names,'empty':row['empty_message_present']}),flush=True)
with (D/'collections-acquired.json').open('x',encoding='utf8',newline='\n') as f:json.dump(collections,f,ensure_ascii=False,indent=2);f.write('\n')
historical=['Mistral-Large-Instruct-2407','Mistral-Large-Instruct-2411','Mistral-Small-Instruct-2409',
 'Mistral-Small-24B-Base-2501','Mistral-Small-24B-Instruct-2501','Mistral-Small-3.1-24B-Base-2503',
 'Mistral-Small-3.1-24B-Instruct-2503','Mistral-Small-3.2-24B-Instruct-2506']
repos=sorted(set('mistralai/'+x for x in historical)|{u for row in collections for u in row['model_links']})
assert len(repos)==17 and collections[-1]['empty_message_present'] and not collections[-1]['model_links']
selected_names=['README.md','config.json','params.json','generation_config.json','processor_config.json','preprocessor_config.json',
 'special_tokens_map.json','tokenizer_config.json','chat_template.jinja','SYSTEM_PROMPT.txt']
def acquire(repo):
 s=session();out=S/'hf'/repo.split('/')[1];out.mkdir();rows=[]
 def fetch(url,name,kind,sha=None):
  resp=s.get(url,timeout=55);resp.raise_for_status();b=resp.content;assert len(b)<2*1024*1024
  p=out/name
  with p.open('xb') as f:f.write(b)
  row=record(p,url,b,repository=repo,revision=sha,final_url=resp.url,status=resp.status_code,kind=kind,state_at_acquisition='unread')
  if name!='metadata.json':row['lines']=len(b.decode('utf8').splitlines())
  rows.append(row)
  with (D/'hf-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  return b
 meta=json.loads(fetch('https://huggingface.co/api/models/'+repo,'metadata.json','revision_and_inventory'))
 sha=meta['sha'];assert re.fullmatch('[a-f0-9]{40}',sha);names={x['rfilename'] for x in meta['siblings']}
 selected=[n for n in selected_names if n in names]+sorted(n for n in names if '/' not in n and n.upper().startswith(('LICENSE','LICENCE')))
 assert 'README.md' in selected and ('config.json' in selected or 'params.json' in selected)
 for name in selected:fetch('https://huggingface.co/'+repo+'/resolve/'+sha+'/'+name,name,'pinned_model_text',sha)
 return {'repository':repo,'revision':sha,'files':[Path(x['path']).name for x in rows],'text_lines':sum(x.get('lines',0) for x in rows),'gated':meta.get('gated')}
errors=[];completed=[]
with ThreadPoolExecutor(max_workers=3) as pool:
 jobs={pool.submit(acquire,repo):repo for repo in repos}
 for job in as_completed(jobs):
  try:row=job.result();completed.append(row);print(json.dumps(row),flush=True)
  except Exception as e:errors.append({'repository':jobs[job],'error':repr(e)});print(json.dumps(errors[-1]),flush=True)
with (D/'hf-status.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'requested':repos,'completed':completed,'errors':errors,'weights_downloaded':0,'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
if errors:raise SystemExit(1)
