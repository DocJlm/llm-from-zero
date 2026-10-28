from pathlib import Path
import datetime,hashlib,json,re,requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
rows=[]
def fetch(url,p,kind,revision=None):
 r=s.get(url,timeout=55);r.raise_for_status();b=r.content;assert len(b)<2*1024*1024
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b,'Existing connector-derived text differs; preserve and investigate.'
 else:
  with p.open('xb') as f:f.write(b)
 row={'path':p.relative_to(R).as_posix(),'url':url,'final_url':r.url,'status':r.status_code,'kind':kind,'revision':revision,
  'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'lines':len(b.decode('utf8').splitlines()),
  'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':'unread'}
 rows.append(row)
 with (D/'supplement-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 return b
# This exact additional checkpoint is linked by the pinned Instruct README.
repo='mistralai/Mistral-Large-3-675B-Instruct-2512-BF16';out=S/'hf'/repo.split('/')[1]
meta=json.loads(fetch('https://huggingface.co/api/models/'+repo,out/'metadata.json','revision_and_inventory'))
sha=meta['sha'];assert re.fullmatch('[a-f0-9]{40}',sha);names={x['rfilename'] for x in meta['siblings']}
selected=[n for n in ['README.md','config.json','params.json','generation_config.json','processor_config.json','special_tokens_map.json','tokenizer_config.json','chat_template.jinja','SYSTEM_PROMPT.txt','LICENSE'] if n in names]
for name in selected:fetch('https://huggingface.co/'+repo+'/resolve/'+sha+'/'+name,out/name,'pinned_model_text',sha)
fetch('https://www.apache.org/licenses/LICENSE-2.0.txt',S/'licenses/Apache-2.0.txt','official_license_text')
fetch('https://mistral.ai/static/licenses/MRL-0.1.md',S/'licenses/MRL-0.1.md','official_license_text')
revision='dded62b5e641816d552098b1b8de578d17121740'
fetch('https://raw.githubusercontent.com/huggingface/transformers/'+revision+'/docs/source/en/model_doc/mistral4.md',
 S/'transformers/docs/source/en/model_doc/mistral4.md','pinned_framework_document',revision)
print(json.dumps({'supplemental_repository':repo,'revision':sha,'files':len(rows),'reading_credit':0}))
