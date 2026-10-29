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
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
assert not git('diff','HEAD','--name-only','--','labs').strip() and not git('ls-files','--','.references').strip()
for rel in start['append_only']:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
for rel in start['maintenance']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
assert (R/'docs/.vitepress/theme/index.js').read_bytes()==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
changed=set(x for x in git('diff','HEAD','--name-only').decode().splitlines() if x)
assert changed==set(start['append_only']+['docs/.vitepress/theme/data/catalog.json']),changed
kept={}
for folder in ['ministral3-adopted-v1','shop-count-cpu-v1','mistral-general-primary-v1','mistral-general-backends-v1','revision-ledger-cpu-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/check-lock.json')['files'] if x['path'] not in start['maintenance']])
kept['general_adopted_phase1']=check([x for x in read(R/'research/mistral-general-adopted-v1/check-lock-phase1.json')['files'] if x['path'] not in start['maintenance']])
kept['revision_lab_20']=check(read(R/'research/revision-ledger-cpu-v1/lab-lock.json')['files'])
current_exceptions=set(start['append_only']+['docs/.vitepress/theme/data/catalog.json'])
kept['modern_small_formal_exact']=check([x for x in read(R/'research/ministral3-formal-v1/formal-lock.json')['files'] if x['path'] not in current_exceptions])
kept['modern_final_source_snapshot_exact']=check([x for x in read(R/'research/ministral3-formal-v1/build-v3-source-snapshot.json')['files'] if x['path'] not in current_exceptions])
prior_append=read(R/'research/ministral3-formal-v1/start.json')['append_only']
kept['early_formal_exact']=check([x for x in read(R/'research/mistral-early-formal-v1/formal-lock.json')['files'] if x['path'] not in set(prior_append)|current_exceptions])
for folder in ['seed-spatial-formal-v1','table-reader-font-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/formal-lock.json')['files'] if x['path']!='docs/.vitepress/theme/data/catalog.json'])
old=read(D/'before/docs/.vitepress/theme/data/catalog.json');new=read(R/'docs/.vitepress/theme/data/catalog.json')
assert len(old)==423 and len(new)==426
by_id={x['id']:x for x in new};assert all(by_id[x['id']]==x for x in old)
sources=0
for name,fields in [('mistral-intake-v1',['primary_sources','connector_responses','derived_files']),('mistral-early-code-v1',['code_files','HF_metadata_and_files','images','discovery_responses']),('mistral-successors-primary-v1',['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files'])]:
 m=read(R/f'research/manifests/{name}.json');sources+=check(sum([m[k] for k in fields],[]))
m=read(R/'research/manifests/ministral3-adopted-v1.json');sources+=check([m['collection']]+m['HF_files']+m['adopted_code_files']+m['scoped_base_code_files']);assert sources==303
m=read(R/'research/manifests/mistral-general-primary-v1.json');sources+=check(m['primary_html']+m['derived_files']+m['original_images']);assert sources==445
sources+=check(read(R/'research/manifests/mistral-general-adopted-v1-phase1.json')['sources']);assert sources==608
sources+=check(read(R/'research/manifests/mistral-general-backends-v1.json')['sources']);assert sources==632
package=read(R/'research/revision-ledger-cpu-v1/package-check.json');check([package['zip']])
web=(R/'docs/public/labs/revision-ledger/revision-ledger-v1.zip').read_bytes();assert hashlib.sha256(web).hexdigest()==package['zip']['sha256']
result={'passed':True,'protected_Lab_index_records':67218,'Lab_worktree_unchanged':True,'old_catalog_entries_preserved':423,'new_catalog_entries':3,'append_only':start['append_only'],'protected_groups':kept,'cumulative_Mistral_sources':sources,'new_sources_and_reading_credit':0,'web_zip_byte_equal':True,'global_theme_index_preserved':True,'production_build_browser_acceptance':False}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
