from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/minimax01-vision-v1/tokenizer';C.mkdir(parents=True,exist_ok=False)
rev='308b79934be140a43a0fb80f82b4e20d0ebe3cb8';rows=[]
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
for name in ['vocab.json','merges.txt','added_tokens.json']:
 url=f'https://huggingface.co/MiniMaxAI/MiniMax-VL-01/resolve/{rev}/{name}'
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-check'}),timeout=60) as response:
  data=response.read();status=response.status
 (C/name).write_bytes(data);rows.append({'url':url,'path':(C/name).relative_to(R).as_posix(),'bytes':len(data),'status':status,'sha256':hashlib.sha256(data).hexdigest(),'read_state':'runtime_payload_not_full_text_read'})
for name in ['tokenizer_config.json']:
 data=(R/'.references/minimax01-primary-v1/hf-vl'/name).read_bytes();(C/name).write_bytes(data)
 rows.append({'path':(C/name).relative_to(R).as_posix(),'mapped_from':'.references/minimax01-primary-v1/hf-vl/'+name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'read_state':'byte_identical_copy_of_read_config'})
(D/'tokenizer-acquisition.json').write_text(json.dumps({'revision':rev,'sources':rows,'weights_downloaded':False},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'bytes':[x['bytes'] for x in rows],'revision':rev}))
