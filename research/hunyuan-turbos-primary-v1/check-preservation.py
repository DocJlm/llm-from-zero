from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
groups=read(R/'research/hunyuan-dense-a13b-formal-v1/preservation-check.json')['old_cache'];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 n+=len(rows)
assert n==1698
checks={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('hunyuan-dense-a13b-formal-v1/final-source-lock.json',90)]:
 rows=read(R/'research'/name);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 checks[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 locks[batch]=len(rows)
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];put(D/'cache-file-index.json',cache)
put(D/'preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'new_cache_files':len(cache),'verified_previous_files':checks,'six_previous_candidate_locks':locks,'all_docs_labs_tracked_bytes_unchanged':True})
sources={}
for p in sorted(D.glob('acquisition-*.json')):
 x=read(p);rows=x if isinstance(x,list) else x.get('sources',[])
 for row in rows:
  if row.get('status')==200:
   assert sha(R/row['path'])==row['sha256'];sources[row['path']]=row
query=read(D/'public-list-query.json');sources[query['path']]={**query,'reading':'public_metadata_only'}
manifest={'date':'2026-10-24','parent_commit':read(D/'start.json')['parent_commit'],'repositories':read(D/'acquisition-primary.json')['repositories'],'unique_network_sources':len(sources),'sources':list(sources.values()),'cache_file_index':rec(D/'cache-file-index.json'),'cache_files':len(cache),'primary_reading_ledger':rec(R/'research/reading/hunyuan-turbos-pages-v1.jsonl'),'scoped_file_ledger':rec(R/'research/reading/hunyuan-turbos-files-v1.jsonl'),'version_review':rec(D/'version-review.json'),'lineage_review':rec(D/'lineage-review.json'),'raw_acquisition_not_read_statuses_are_historical':True,'upstream_snapshots_committed':False,'weights_downloaded':False,'upstream_model_code_executed':False}
put(R/'research/manifests/hunyuan-turbos-primary-v1.json',manifest);print({'passed':True,'old_cache':n,'new_cache':len(cache),'unique_network_sources':len(sources)})
