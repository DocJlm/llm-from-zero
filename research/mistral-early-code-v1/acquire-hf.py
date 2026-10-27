from pathlib import Path
import datetime,hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/mistral-early-code-v1/hf'
S.mkdir(parents=True,exist_ok=True)
session=requests.Session();session.trust_env=False
session.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
rows=[]
def fetch(url,path,kind,repo,commit=None):
    assert not path.exists();response=session.get(url,timeout=60);response.raise_for_status();b=response.content
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(b)
    row={'url':url,'final_url':response.url,'status_code':response.status_code,'repository':repo,'commit':commit,'kind':kind,
        'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'path':path.relative_to(R).as_posix(),
        'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_at_acquisition':'unread'}
    rows.append(row)
    with (D/'hf-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    return b
for short in ['Mistral-7B-v0.1','Mixtral-8x7B-v0.1']:
    repo='mistralai/'+short
    meta=json.loads(fetch('https://huggingface.co/api/models/'+repo,S/short/'metadata.json','model_metadata',repo))
    sha=meta['sha'];assert len(sha)==40
    names={x['rfilename'] for x in meta['siblings']}
    selected=[x for x in ['README.md','config.json','params.json','generation_config.json','LICENSE'] if x in names]
    assert 'README.md' in selected and 'config.json' in selected
    for name in selected:fetch('https://huggingface.co/'+repo+'/resolve/'+sha+'/'+name,S/short/name,'pinned_text_file',repo,sha)
    print(json.dumps({'repository':repo,'commit':sha,'files':selected,'weights_downloaded':False}),flush=True)
