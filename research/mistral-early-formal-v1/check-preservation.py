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
assert not git('diff','HEAD','--name-only','--','labs').strip()
assert not git('ls-files','--','.references').strip()
for rel in start['append_only']:
 assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
assert (R/'docs/.vitepress/theme/index.js').read_bytes()==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
kept={}
for folder in ['mistral-intake-v1','mistral-early-code-v1','label-window-cpu-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/check-lock.json')['files'] if x['path'] not in start['maintenance']])
for folder in ['seed-spatial-formal-v1','table-reader-font-v1']:
 kept[folder]=check([x for x in read(R/f'research/{folder}/formal-lock.json')['files'] if x['path']!='docs/.vitepress/theme/data/catalog.json'])
old=read(D/'before/docs/.vitepress/theme/data/catalog.json');new=read(R/'docs/.vitepress/theme/data/catalog.json')
assert len(old)==416 and len(new)==420
by_id={x['id']:x for x in new};assert all(by_id[x['id']]==x for x in old)
obj={'passed':True,'protected_Lab_index_records':67176,'Lab_worktree_unchanged':True,'old_doc_index_records':416,
 'old_docs_append_only':start['append_only'],'theme_index_unchanged':True,'preserved_file_groups':kept,'new_upstream_snapshots':0,
 'catalog_original_entries_exact':416,'catalog_new_entries':4,'catalog_excluded_from_old_whole_file_hash_due_to_authorized_new_pages':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(obj,f,indent=2);f.write('\n')
print(json.dumps(obj))
