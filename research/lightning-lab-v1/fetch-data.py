from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/lightning-lab-v1';C.mkdir(exist_ok=False)
rev='57cf223b177e99636c7711a0f179e9fdc9c38e8a';tree=json.loads((R/'.references/minimax01-primary-v1/github-tree.json').read_bytes());known={x['path']:x for x in tree['tree']};rows=[]
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
for lang in ['english','chinese']:
 rel=f'evaluation/MR-NIAH/data/{lang}/2048_tokens.jsonl';url=f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-01/{rev}/{rel}'
 with opener.open(url,timeout=60) as response:data=response.read();status=response.status
 blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest();assert blob==known[rel]['sha'] and len(data)==known[rel]['size']
 p=C/(lang+'-2048.jsonl');p.write_bytes(data)
 records=[json.loads(x) for x in data.splitlines() if x.strip()]
 rows.append({'url':url,'path':p.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob_sha1':blob,'status':status,'records':len(records),'keys':sorted({k for x in records for k in x}),'read_state':'parsed_all_record_structure_not_all_dialogue_read'})
 print(json.dumps({'language':lang,'records':len(records),'keys':rows[-1]['keys'],'first_metadata':{k:v for k,v in records[0].items() if k!='messages'},'first_messages':records[0].get('messages',[])},ensure_ascii=False),flush=True)
(D/'dataset-acquisition.json').write_text(json.dumps({'revision':rev,'sources':rows,'scope':'two2048files only, no all-length dataset acquisition or full dialogue reading'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
