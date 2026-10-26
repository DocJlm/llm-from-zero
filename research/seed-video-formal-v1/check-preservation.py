from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def check(rows):
    for row in rows:
        raw=(R/row['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(raw)==row['bytes'],row['path']
    return len(rows)
append=read(D/'integration.json')['append_only']
for rel in append:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes()),rel
roots=read(D/'lab-root-preservation.json');exact=check([r for r in roots if r['path'] not in append]);assert exact==72
index=subprocess.check_output(['git','ls-files','-s','-z','--','labs/152-turning-boat','labs/153-beat-preservation'],cwd=R)
assert index==(D/'old-lab-index.bin').read_bytes()
diff=subprocess.check_output(['git','diff','--name-only','--','labs/152-turning-boat','labs/153-beat-preservation'],cwd=R).decode().splitlines()
assert set(diff)=={'labs/152-turning-boat/README.md','labs/153-beat-preservation/README.md'}
source=read(R/'research/manifests/seed-video-primary-v1.json');count=check(source['primary_sources']+source['derived_files']);assert count==192
assert check(read(R/'research/seed-video-primary-v1/check-lock.json')['files'])==13
excluded=set(append+['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'])
previous=check([r for r in read(R/'research/seed-image-formal-v1/formal-lock.json')['files'] if r['path'] not in excluded])
assert previous==35
rel='docs/.vitepress/theme/index.js';raw=(R/rel).read_bytes()
extra=''.join("\n    app.component('"+name+"', defineAsyncComponent(() => import('./components/"+name+".vue')))" for name in ['CausalVideoBudgetLab','AVTimelineLab','VideoEvidenceLab']).encode()
assert raw.count(extra)==1 and raw.replace(extra,b'')==(D/'before'/rel).read_bytes()
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
out={'passed':True,'source_records_rehashed':count,'source_check_files_rehashed':13,'previous_formal_exact':previous,
     'old_lab_root_files':74,'old_lab_root_exact':72,'old_lab_READMEs_append_only':2,'old_lab_tracked_index_records':len(index.split(b'\0'))-1,
     'old_lab_other_tracked_worktree_changes':0,'ignored_weights_rehashed':False,'existing_entrances_append_only':append,
     'theme_registration_only':True,'upstream_snapshots_untracked':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
