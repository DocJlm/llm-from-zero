from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
    return len(rows)
start=read(D/'start.json');assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','HEAD','--name-only').strip()
assert not git('diff','--cached','--name-only').strip()
for name,scope in [('docs','docs/zh-cn'),('labs','labs')]:assert git('ls-files','-s','-z','--',scope)==(D/(name+'-index.bin')).read_bytes()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
assert not git('ls-files','--','.references').strip()
old=[]
for name,fields in [('mistral-intake-v1',['primary_sources','connector_responses','derived_files']),
 ('mistral-early-code-v1',['code_files','HF_metadata_and_files','images','discovery_responses']),
 ('mistral-successors-primary-v1',['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files'])]:
    m=read(R/f'research/manifests/{name}.json');old.extend(x for field in fields for x in m[field])
m=read(R/'research/manifests/ministral3-adopted-v1.json');old.extend([m['collection']]+m['HF_files']+m['adopted_code_files']+m['scoped_base_code_files'])
m=read(R/'research/manifests/mistral-general-primary-v1.json');old.extend(m['primary_html']+m['derived_files']+m['original_images'])
old.extend(read(R/'research/manifests/mistral-general-adopted-v1-phase1.json')['sources'])
old.extend(read(R/'research/manifests/mistral-general-backends-v1.json')['sources'])
old.extend(read(R/'research/magistral-primary-v1/check-lock.json')['source_files'])
old.extend(read(R/'research/manifests/magistral-adopted-v1.json')['sources'])
assert len(old)==len({x['path'] for x in old})==749;check(old)
formal=check(read(R/'research/mistral-general-formal-v1/formal-lock.json')['files']);assert formal==33
prior=check([x for x in read(R/'research/magistral-adopted-v1/check-lock.json')['files'] if x['path'] not in start['before_files']])
lab=read(D/'lab-lock-v2.json')['files'];assert check(lab)==23
assert {x['path'] for x in lab}=={p.relative_to(R).as_posix() for p in (R/'labs/163-operation-order').rglob('*') if p.is_file()}
result=dict(passed=True,earlier_source_snapshots=749,new_upstream_source_snapshots=0,formal_files=33,
    previous_adoption_records=prior,new_lab_files=23,old_docs_index_unchanged=426,old_lab_index_unchanged=67218,
    expected_lab_index_after_staging=67241,old_tracked_files_unchanged=True,maintenance_before_bytes_preserved=True)
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
