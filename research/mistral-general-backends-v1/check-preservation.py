from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def check(rows):
 for x in rows:
  b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
 return len(rows)
start=read(D/'start.json');assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
 assert git('ls-files','-s','-z','--',rel)==(D/(name+'-index.bin')).read_bytes()
 assert not git('diff','HEAD','--name-only','--',rel).strip()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
assert not git('ls-files','--','.references').strip()
assert not git('diff','HEAD','--name-only').strip()
kept={}
for folder in ['ministral3-adopted-v1','shop-count-cpu-v1','mistral-general-primary-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/check-lock.json')['files'] if x['path'] not in start['before_files']])
kept['general_adopted_phase1']=check([x for x in read(R/'research/mistral-general-adopted-v1/check-lock-phase1.json')['files'] if x['path'] not in start['before_files']])
kept['modern_small_formal']=check(read(R/'research/ministral3-formal-v1/formal-lock.json')['files'])
kept['modern_final_production_snapshot']=check(read(R/'research/ministral3-formal-v1/build-v3-source-snapshot.json')['files'])
append_paths=read(R/'research/ministral3-formal-v1/start.json')['append_only']
kept['early_formal_exact']=check([x for x in read(R/'research/mistral-early-formal-v1/formal-lock.json')['files'] if x['path'] not in append_paths])
for folder in ['seed-spatial-formal-v1','table-reader-font-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/formal-lock.json')['files'] if x['path']!='docs/.vitepress/theme/data/catalog.json'])
old=0
for name,fields in [('mistral-intake-v1',['primary_sources','connector_responses','derived_files']),
 ('mistral-early-code-v1',['code_files','HF_metadata_and_files','images','discovery_responses']),
 ('mistral-successors-primary-v1',['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files'])]:
 m=read(R/f'research/manifests/{name}.json');old+=check(sum([m[k] for k in fields],[]))
m=read(R/'research/manifests/ministral3-adopted-v1.json')
old+=check([m['collection']]+m['HF_files']+m['adopted_code_files']+m['scoped_base_code_files']);assert old==303
m=read(R/'research/manifests/mistral-general-primary-v1.json')
old+=check(m['primary_html']+m['derived_files']+m['original_images']);assert old==445
old+=check(read(R/'research/manifests/mistral-general-adopted-v1-phase1.json')['sources']);assert old==608
new=read(R/f'research/manifests/{D.name}.json')['sources']
assert check(new)==24 and len({x['path'] for x in new})==24
assert {str(p.relative_to(R).as_posix()) for p in (R/'.references'/D.name).rglob('*') if p.is_file()}=={x['path'] for x in new}
result={'passed':True,'old_sources_preserved':old,'new_primary_and_derived_source_files_verified':len(new),'cumulative_Mistral_sources':old+len(new),
 'protected_file_groups':kept,'old_docs_index_records_unchanged':423,'old_Lab_index_records_unchanged':67198,
 'before_maintenance_bytes_unchanged':True,'old_tracked_worktree_unchanged':True,'source_snapshots_tracked':False}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
