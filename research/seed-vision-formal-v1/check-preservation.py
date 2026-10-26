"""Verify inherited artifacts and the exact boundary of this additive integration."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='98b4ce5d13c536a28a2249d139c41d394a3ddfe1'
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for row in rows:
        b=(R/row['path']).read_bytes()
        assert hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(b)==row['bytes'],row['path']
    return len(rows)
sources={}
for name in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1','seed-vision-code-v1']:
    m=read(f'research/manifests/{name}.json');sources[name]=check(m['primary_sources']+m['derived_files'])
assert sum(sources.values())==636
assert check(read('research/seed-prover-formal-v1/lab-preservation.json'))==105
rows=read(f'research/{D.name}/lab113-preservation.json');assert len(rows)==253
exact=[r for r in rows if r['path']!='labs/113-unified-multimodal/README.md']
assert check(exact)==252
appended=read(f'research/{D.name}/integration.json')['append_only_existing']
for rel in appended:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes()
    assert new.startswith(old) and len(new)>len(old),rel
old_formal=read('research/seed-prover-formal-v1/formal-lock.json')['files']
exceptions={'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'}
assert check([r for r in old_formal if r['path'] not in exceptions])==12
old_index=(D/'before/docs/.vitepress/theme/index.js').read_bytes()
new_index=(R/'docs/.vitepress/theme/index.js').read_bytes()
inserted=new_index
for name in ['VisionBudgetLab','BagelMechanismLab']:
    lines=inserted.splitlines(keepends=True);matches=[line for line in lines if name.encode() in line]
    assert len(matches)==1,(name,matches)
    inserted=inserted.replace(matches[0],b'',1)
assert inserted==old_index
catalog_path='docs/.vitepress/theme/data/catalog.json'
before=json.loads(subprocess.check_output(['git','show',BASE+':'+catalog_path],cwd=R))
after=read(catalog_path);old={r['id']:r for r in before};new={r['id']:r for r in after}
assert len(old)==393 and len(new)==396
assert set(new)-set(old)=={'model-seed-vision','paper-seed-vl','paper-bagel'}
assert all(new[k]==v for k,v in old.items())
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==396
out={'passed':True,'baseline':BASE,'source_records':sources,'source_records_total':636,
 'old_Lab63_64_exact_files':105,'old_Lab113_files':253,'old_Lab113_exact_files':252,
 'append_only_existing_files':appended,'old_formal_exact_files':12,
 'old_formal_exceptions_verified':['theme index only adds two lazy registrations','catalog retains all393 old entries'],
 'old_catalog_entries_preserved':393,'new_catalog_entries':3,'formal_content':389,'navigation':7,
 'source_snapshots_not_tracked':True}
with (D/'preservation-check.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
