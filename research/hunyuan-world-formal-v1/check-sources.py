from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
locks=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for name in ['hunyuan-world-primary-v1','hunyuan-world-geometry-v1','hunyuan-world-history-v1','hunyuan-world-revisions-v1','doorway-world-assets-v1']:
    locks+=read(R/'research/manifests'/f'{name}.json')['files']
locks={r['path']:r for r in locks};assert len(locks)==176
for row in locks.values():
    p=(R/row['path']).resolve();assert p.is_relative_to(R.resolve()) and sha(p)==row['sha256'] and p.stat().st_size==row['bytes'],row['path']
old=read(R/'research/manifests/doorway-world-core-v1.json')['lab_files']
for name in ['doorway-world-assets-v1','doorway-world-run-v1']:
    m=read(R/'research/manifests'/f'{name}.json');old+=m['new_lab_files']+m['changed_lab_files']
old={r['path']:r for r in old};assert len(old)==4263
for row in old.values():assert sha(R/row['path'])==row['sha256'],row['path']
assert not subprocess.check_output(['git','diff','--name-only','--','labs','package.json','package-lock.json','research/hunyuan-world-revisions-v1/candidates'],cwd=R).strip()
candidate=[{'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted((R/'research/hunyuan-world-revisions-v1/candidates').glob('*.md'))]
result={'passed':True,'fixed_sources':176,'source_locks':list(locks.values()),'old_Lab_files_preserved':4263,'old_Lab_locks':list(old.values()),
        'candidates':candidate,'new_full_reading_credit':0,'new_Datawhale_credit':0,'new_source_acquisition':0,
        'retained_scope':'World1 v2,Mirror v1,Play v1,World2 v1 and separate World1.5 report previously read; Mirror/Play v2 only previously adopted portions; WorldCompass independent body remains unread',
        'latest_versions_claimed':False,'public_release_freshness_audit_still_required':True,'dependencies_unchanged':True}
with (D/'source-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'fixed_sources':176,'old_Lab_files_preserved':4263,'new_reading_credit':0}))
