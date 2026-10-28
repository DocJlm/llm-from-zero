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
assert (R/'docs/.vitepress/theme/index.js').read_bytes()==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
kept={}
for folder in ['ministral3-adopted-v1','shop-count-cpu-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/check-lock.json')['files'] if x['path'] not in start['maintenance']])
early=read(R/'research/mistral-early-formal-v1/formal-lock.json')['files']
kept['early_formal_exact']=check([x for x in early if x['path'] not in start['append_only']]);assert kept['early_formal_exact']==33
assert len([x for x in early if x['path'] in start['append_only']])==2
for folder in ['seed-spatial-formal-v1','table-reader-font-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/formal-lock.json')['files'] if x['path']!='docs/.vitepress/theme/data/catalog.json'])
old=read(D/'before/docs/.vitepress/theme/data/catalog.json');new=read(R/'docs/.vitepress/theme/data/catalog.json');assert len(old)==420 and len(new)==423
by_id={x['id']:x for x in new};assert all(by_id[x['id']]==x for x in old)
sources=0
for name,fields in [('mistral-intake-v1',['primary_sources','connector_responses','derived_files']),('mistral-early-code-v1',['code_files','HF_metadata_and_files','images','discovery_responses']),('mistral-successors-primary-v1',['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files'])]:
 m=read(R/f'research/manifests/{name}.json');sources+=check(sum([m[k] for k in fields],[]))
m=read(R/'research/manifests/ministral3-adopted-v1.json');sources+=check([m['collection']]+m['HF_files']+m['adopted_code_files']+m['scoped_base_code_files']);assert sources==303
obj={'passed':True,'protected_Lab_index_records':67198,'Lab_worktree_unchanged':True,'old_doc_index_records':420,
 'old_docs_append_only':start['append_only'],'early_formal_exact_files':33,'early_formal_append_only_files':2,
 'theme_index_unchanged':True,'preserved_file_groups':kept,'old_Mistral_source_files':303,'new_upstream_snapshots':0,
 'catalog_original_entries_exact':420,'catalog_new_entries':3,'catalog_excluded_from_old_whole_file_hash_due_to_authorized_new_pages':True}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
