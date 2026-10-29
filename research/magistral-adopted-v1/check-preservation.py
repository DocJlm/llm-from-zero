from pathlib import Path
import hashlib, json, subprocess

D=Path(__file__).resolve().parent
R=D.parents[1]
M=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
def read(p): return json.loads(p.read_bytes())
def check(rows):
    for row in rows:
        b=(R/row['path']).read_bytes()
        assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'], row['path']
    return len(rows)
def git(*args): return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)

assert git('rev-parse','HEAD').decode().strip()==read(D/'start.json')['parent_commit']
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','--','.references').strip()
for name,scope in [('docs','docs/zh-cn'),('labs','labs')]:
    assert git('ls-files','-s','-z','--',scope)==(D/(name+'-index.bin')).read_bytes()
for rel in M: assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
old=[]
for name,fields in [
    ('mistral-intake-v1',['primary_sources','connector_responses','derived_files']),
    ('mistral-early-code-v1',['code_files','HF_metadata_and_files','images','discovery_responses']),
    ('mistral-successors-primary-v1',['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files'])]:
    obj=read(R/f'research/manifests/{name}.json')
    old.extend(x for field in fields for x in obj[field])
obj=read(R/'research/manifests/ministral3-adopted-v1.json')
old.extend([obj['collection']]+obj['HF_files']+obj['adopted_code_files']+obj['scoped_base_code_files'])
obj=read(R/'research/manifests/mistral-general-primary-v1.json')
old.extend(obj['primary_html']+obj['derived_files']+obj['original_images'])
old.extend(read(R/'research/manifests/mistral-general-adopted-v1-phase1.json')['sources'])
old.extend(read(R/'research/manifests/mistral-general-backends-v1.json')['sources'])
old.extend(read(R/'research/magistral-primary-v1/check-lock.json')['source_files'])
assert len(old)==len({x['path'] for x in old})==685
check(old)
formal=read(R/'research/mistral-general-formal-v1/formal-lock.json')['files']
assert check(formal)==33
prior=read(R/'research/magistral-primary-v1/check-lock.json')['files']
prior_kept=check([x for x in prior if x['path'] not in M])
current=[json.loads(x) for x in (R/'research/reading/magistral-adopted-v1.jsonl').read_text('utf8').splitlines()]
assert check(current)==54
result=dict(passed=True, earlier_sources=685, new_sources=64, cumulative_Mistral_sources=749,
    current_general_formal_files=33, prior_primary_research_records=prior_kept,
    new_reading_records=54, docs_index_unchanged=426, labs_index_unchanged=67218,
    old_tracked_worktree_unchanged=True, before_maintenance_bytes_unchanged=True)
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
