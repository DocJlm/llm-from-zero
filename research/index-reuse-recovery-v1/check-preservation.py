from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(rows):
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
old=read(R/'research/index-reuse-core-v1/preservation-check.json');groups=old['old_cache'];count=0
for g in groups:
 rows=read(R/'research'/g['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2552
historical=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(historical);assert len(historical)==65
locks={}
for batch in old['seventeen_candidate_locks']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');verify(rows);locks[batch]=len(rows)
changed={'labs/149-index-reuse/'+n for n in ['README.md','SOURCES.md','training-design.md']}
core=read(R/'research/index-reuse-core-v1/final-draft-source-lock.json')
for row in core:
 p=D/'before/lab-core'/Path(row['path']).name if row['path'] in changed else R/row['path']
 assert sha(p)==row['sha256'],str(p)
locks['index-reuse-core-v1']=len(core)
for batch,expected in old['lab_files'].items():
 rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==expected;verify(rows)
prior=read(R/'research/hunyuan-hy3-formal-v1/final-source-lock.json');verify(prior);assert len(prior)==140
tensors=read(R/'research/state-budget-recovery-v1/local-tensor-index.json')['files']+read(R/'research/rule-drafts-recovery-v1/local-tensor-index.json')['files'];verify(tensors);assert len(tensors)==32
corefiles=read(R/'research/index-reuse-core-v1/lab-file-index.json');assert len(corefiles)==34
for row in corefiles:
 p=D/'before/lab-core'/Path(row['path']).name if row['path'] in changed else R/row['path'];assert sha(p)==row['sha256'],str(p)
pack=read(R/'research/index-reuse-core-v1/package-core-v1.json');verify([pack['archive']])
assert (R/'.gitignore').read_bytes()==(D/'before/.gitignore').read_bytes()+b'\nlabs/149-index-reuse/**/*.pt*\n'
newtensors=sorted(L.rglob('*.pt'));assert len(newtensors)==19
for p in newtensors:assert subprocess.run(['git','check-ignore','--quiet','--',p.relative_to(R).as_posix()],cwd=R).returncode==0
result={'passed':True,'old_cache_files':count,'old_cache':groups,'historical_mamba_sources':65,'eighteen_candidate_locks':locks,'lab_files':old['lab_files'],'local_only_tensors_unchanged':32,'latest_formal_source_lock':140,'core_lab_unchanged_files':31,'core_lab_document_changes_with_before_sha':sorted(changed),'core_package_unchanged':True,'gitignore_append_only':True,'current_local_tensors_ignored':19,'new_source_reading_credit':0}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','eighteen_candidate_locks']})
