from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for row in rows:
        raw=(R/row['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(raw)==row['bytes'],row['path']
    return len(rows)
count=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1','seed-vision-code-v1','seed-image-primary-v1','seed-image-support-v1']:
    m=read(f'research/manifests/{name}.json');count+=check(m['primary_sources']+m['derived_files'])
assert count==1004
append=read('research/seed-image-formal-v1/integration.json')['append_only_existing']
for rel in append:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes()),rel
labs=read('research/seed-image-formal-v1/lab-preservation.json')
exact=[r for r in labs if r['path'] not in append]
assert check(exact)==5710
old=read('research/seed-vision-formal-v1/formal-lock-v2.json')['files']
exclude=set(append+['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'])
assert check([r for r in old if r['path'] not in exclude])==20
rel='docs/.vitepress/theme/index.js';raw=(R/rel).read_bytes()
extra=b"\n    app.component('RewardContractLab', defineAsyncComponent(() => import('./components/RewardContractLab.vue')))\n    app.component('ImageAccelerationLab', defineAsyncComponent(() => import('./components/ImageAccelerationLab.vue')))"
assert raw.count(extra)==1 and raw.replace(extra,b'')==(D/'before'/rel).read_bytes()
old_catalog=json.loads((D/'before/docs/.vitepress/theme/data/catalog.json').read_bytes())
now={r['id']:r for r in read('docs/.vitepress/theme/data/catalog.json')}
assert all(now[r['id']]==r for r in old_catalog)
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
result={'passed':True,'source_records_rehashed':count,'old_lab_files':5712,'old_lab_exact':5710,
        'old_lab_READMEs_append_only':2,'old_formal_exact':20,'old_catalog_entries_preserved':len(old_catalog),
        'existing_entrances_append_only':append,'theme_registration_only':True,'upstream_snapshots_untracked':True}
with (D/'preservation-check.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
