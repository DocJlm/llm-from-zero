from pathlib import Path
import json,hashlib,urllib.request,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/minimax01-code-v1';C.mkdir(exist_ok=True)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
rows=[]
def fetch(url,name):
 p=C/name;assert not p.exists()
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-check'}),timeout=60) as r:
  data=r.read();status=r.status;final=r.url
 p.write_bytes(data)
 rows.append({'url':url,'final_url':final,'status':status,'path':p.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'read_scope':'acquired_not_yet_read'})
 return data
meta=json.loads(fetch('https://huggingface.co/api/models/MiniMaxAI/MiniMax-Text-01-hf','hf-native-meta.json'))
rev=meta['sha']
for name in ['config.json','tokenizer_config.json']:
 fetch(f'https://huggingface.co/MiniMaxAI/MiniMax-Text-01-hf/resolve/{rev}/{name}','hf-native-'+name)
report={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'hf_native_revision':rev,'sources':rows,'weights_downloaded':False,'tokenizer_payload_downloaded':False}
(D/'native-acquisition.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'revision':rev,'bytes':[r['bytes'] for r in rows]}))
