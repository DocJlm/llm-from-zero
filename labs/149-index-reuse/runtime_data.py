"""Role-specific, hash-checked data reads; no generator or answer oracle import."""
from pathlib import Path
import json,hashlib,re
import codec
from common import require,integer,digest
def load(root,name):
 require(name in ['train','validation','public','answers'],'Role file');root=Path(root);manifest=json.loads((root/'manifest.json').read_bytes());require(manifest['schema']=='lab149-data-v1','Dataset schema');entry=next(x for x in manifest['files'] if x['path']==name+'.jsonl');data=(root/(name+'.jsonl')).read_bytes();require(len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256'],'Dataset file mismatch');rows=[json.loads(x) for x in data.decode('utf8').splitlines()];return rows,digest(manifest)
def validate_row(r,labelled):
 fields={'id','world_id','world_identity','split','kind','length','style','mode','prompt','base_variant','record_byte_spans'}|({'answer','evidence'} if labelled else set());require(type(r) is dict and set(r)==fields,'Row fields');require(re.fullmatch(r'[a-f0-9]{16}-q[0-5]-l[0-2]-(standard|transfer)-(direct|evidence)',r['id']) is not None,'Request ID');require(r['id'].startswith(r['world_id']+'-') and re.fullmatch('[a-f0-9]{64}',r['world_identity']) is not None and r['world_id']==r['world_identity'][:16],'World identity');require(r['mode'] in ('direct','evidence') and r['id'].endswith('-'+r['mode']) and type(r['prompt']) is str and type(r['base_variant']) is bool,'Mode/text');require(integer(r['length'],0,2) and r['style'] in ('standard','transfer') and f'-l{r["length"]}-{r["style"]}-' in r['id'],'Variant identity');require(type(r['record_byte_spans']) is dict and set(r['record_byte_spans'])=={f'E{i:02d}' for i in range(24)},'Record span keys')
 for eid,pair in r['record_byte_spans'].items():require(type(pair) is list and len(pair)==2 and all(integer(x,0,len(r['prompt'].encode())) for x in pair) and pair[0]<pair[1] and r['prompt'].encode()[pair[0]:pair[1]].startswith((eid+': ').encode()),'Record span')
 if labelled:codec.target(r['answer'],r['evidence'],r['mode'])
def training_groups(root,split):
 require(split in ('train','validation'),'Training role');rows,identity=load(root,split);require(rows and len(rows)%2==0,'Mode pair count');groups=[];seen=set()
 for i in range(0,len(rows),2):
  a,b=rows[i:i+2];validate_row(a,True);validate_row(b,True);qid=a['id'].rsplit('-',1)[0];require(a['mode']=='direct' and b['mode']=='evidence' and b['id'].rsplit('-',1)[0]==qid and qid not in seen,'Mode pair IDs');seen.add(qid);require(a['split']==b['split']==split and all(a[k]==b[k] for k in ['world_id','world_identity','prompt','answer','evidence']),'Mode pair content');groups.append([a,b])
 return groups,identity
def public(root):
 rows,identity=load(root,'public');seen=set()
 for r in rows:validate_row(r,False);require(r['id'] not in seen and r['split'] in ('test','transfer'),'Public identity');seen.add(r['id'])
 return rows,identity
def select(rows,split,length,style,worlds,modes):
 require(split in ('test','transfer') and integer(length,0,2) and style in ('standard','transfer') and integer(worlds,1,128) and modes in ('all','direct','evidence'),'Selection settings');matched=[r for r in rows if r['split']==split and r['length']==length and r['style']==style and (modes=='all' or r['mode']==modes)];order=list(dict.fromkeys(r['world_id'] for r in matched));require(len(order)>=worlds,'Not enough matching worlds');chosen=set(order[:worlds]);result=[r for r in matched if r['world_id'] in chosen];require(len(result)==worlds*6*(2 if modes=='all' else 1),'Complete task/mode selection');return result
