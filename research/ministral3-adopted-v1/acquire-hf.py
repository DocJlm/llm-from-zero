from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
S.mkdir();(S/'hf').mkdir()
def session():
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'};return s
url='https://huggingface.co/collections/mistralai/ministral-3'
r=session().get(url,timeout=60);r.raise_for_status();p=S/'collection.html';p.write_bytes(r.content)
collection={'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(r.content),'sha256':hashlib.sha256(r.content).hexdigest(),
 'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Nine model links and precision notes observed; not full HTML code read.'}
with (D/'collection-acquired.json').open('x',encoding='utf8',newline='\n') as f:json.dump(collection,f,indent=2);f.write('\n')
repos=['Ministral-3-'+size+'-'+kind+'-2512' for size in ['3B','8B','14B'] for kind in ['Base','Instruct','Reasoning']]
assert all(('mistralai/'+name).encode() in r.content for name in repos)
selected_names=['README.md','config.json','params.json','generation_config.json','processor_config.json','preprocessor_config.json','special_tokens_map.json','chat_template.jinja','LICENSE','LICENSE.md','LICENSE.txt']
def acquire(short):
 s=session();repo='mistralai/'+short;out=S/'hf'/short;out.mkdir();rows=[]
 def fetch(url,name,kind,sha=None):
  resp=s.get(url,timeout=60);resp.raise_for_status();b=resp.content;assert len(b)<2*1024*1024
  p=out/name
  with p.open('xb') as f:f.write(b)
  row={'repository':repo,'revision':sha,'path':p.relative_to(R).as_posix(),'url':url,'final_url':resp.url,'status':200,'bytes':len(b),
   'sha256':hashlib.sha256(b).hexdigest(),'kind':kind,'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':'unread'}
  if name!='metadata.json':row['lines']=len(b.decode('utf8').splitlines())
  rows.append(row);return b
 meta=json.loads(fetch('https://huggingface.co/api/models/'+repo,'metadata.json','revision_and_file_inventory'))
 sha=meta['sha'];assert len(sha)==40;names={x['rfilename'] for x in meta['siblings']};selected=[n for n in selected_names if n in names]
 assert 'README.md' in selected and 'config.json' in selected and 'params.json' in selected
 for name in selected:fetch('https://huggingface.co/'+repo+'/resolve/'+sha+'/'+name,name,'pinned_model_text',sha)
 return rows
with ThreadPoolExecutor(max_workers=3) as pool:
 for rows in pool.map(acquire,repos):
  with (D/'hf-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:
   for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  print(json.dumps({'repository':rows[0]['repository'],'revision':rows[-1]['revision'],'files':[Path(x['path']).name for x in rows],
   'text_lines':sum(x.get('lines',0) for x in rows),'read_credit_from_download':0}),flush=True)
