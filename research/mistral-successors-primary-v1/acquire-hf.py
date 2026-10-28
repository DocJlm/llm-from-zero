from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name/'hf'
S.mkdir()
repos=['Mistral-7B-Instruct-v0.2','Mistral-7B-v0.3','Mistral-7B-Instruct-v0.3','Mixtral-8x22B-v0.1','Mixtral-8x22B-Instruct-v0.1','Mistral-Nemo-Base-2407','Mistral-Nemo-Instruct-2407','Ministral-8B-Instruct-2410']
def acquire(short):
 session=requests.Session();session.trust_env=False;session.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 repo='mistralai/'+short;out=S/short;out.mkdir();rows=[]
 def fetch(url,name,kind,sha=None):
  response=session.get(url,timeout=60);response.raise_for_status();b=response.content;assert len(b)<2*1024*1024
  p=out/name
  with p.open('xb') as f:f.write(b)
  row={'repository':repo,'revision':sha,'path':p.relative_to(R).as_posix(),'url':url,'final_url':response.url,'status':200,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'kind':kind,
   'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':'unread'}
  if name!='metadata.json':row['lines']=len(b.decode('utf8').splitlines())
  rows.append(row);return b
 meta=json.loads(fetch('https://huggingface.co/api/models/'+repo,'metadata.json','revision_and_file_inventory'))
 sha=meta['sha'];assert len(sha)==40;names={x['rfilename'] for x in meta['siblings']}
 selected=[n for n in ['README.md','config.json','params.json','generation_config.json','LICENSE','LICENSE.md'] if n in names]
 assert 'README.md' in selected and 'config.json' in selected
 for name in selected:fetch('https://huggingface.co/'+repo+'/resolve/'+sha+'/'+name,name,'pinned_model_text',sha)
 return rows
with ThreadPoolExecutor(max_workers=4) as pool:
 for rows in pool.map(acquire,repos):
  with (D/'hf-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:
   for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  print(json.dumps({'repository':rows[0]['repository'],'revision':rows[-1]['revision'],'files':[Path(x['path']).name for x in rows],'text_lines':sum(x.get('lines',0) for x in rows),'read_credit_from_download':0}),flush=True)
