from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
groups=read(R/'research/mode-boundaries-lab-v1/preservation-check.json')['old_cache'];count=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 count+=len(rows)
assert count==1698
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');locks[batch]=len(rows)
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
labcounts={}
for batch,expected in [('expert-cache-lab-v1',72),('mode-boundaries-lab-v1',99)]:
 rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==expected
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 labcounts[batch]=len(rows)
prior=read(R/'research/hunyuan-large-formal-v1/final-source-lock.json');changed=[]
for row in prior:
 p=R/row['path']
 if sha(p)!=row['sha256']:
  assert sha(D/'before'/row['path'])==row['sha256'],row['path'];changed.append(row['path'])
for row in read(D/'backlink-insertions.json'):
 p=R/row['path'];data=p.read_bytes();assert data.count(row['addition'].encode())==1;assert hashlib.sha256(data.replace(row['addition'].encode(),b'',1)).hexdigest()==row['old_sha256']
assets=read(D/'published-assets.json')
for row in assets:assert sha(R/row['path'])==row['sha256']
shape=read(R/'labs/146-mode-boundaries/source-contracts.json')['snapshots'];expected={'Hunyuan-0.5B-Instruct':(24,1024,16,8,128),'Hunyuan-1.8B-Instruct':(32,2048,16,4,128),'Hunyuan-4B-Instruct':(36,3072,32,8,128),'Hunyuan-7B-Instruct':(32,4096,32,8,128),'Hunyuan-A13B-Instruct':(32,4096,32,8,128)}
for name,values in expected.items():
 row=next(x for x in shape if x['id']=='current:'+name);assert tuple(row[x] for x in ['layers','hidden','q_heads','kv_heads','head_dim'])==values,name
result={'passed':True,'old_cache_files':count,'old_cache':groups,'six_candidate_locks':locks,'lab_files':labcounts,'previous_formal_lock':len(prior),'previous_formal_unchanged':len(prior)-len(changed),'previous_formal_changed_with_before_snapshots':changed,'backlinks_old_bytes_recoverable':6,'assets_locked':len(assets),'five_published_geometry_identities_match':True,'new_source_reading_credit':0}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','six_candidate_locks','previous_formal_changed_with_before_snapshots']})
