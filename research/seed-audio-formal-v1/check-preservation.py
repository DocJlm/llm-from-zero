from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
    return len(rows)
append=read(D/'integration.json')['append_only']
for rel in append:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes()),rel
roots=read(D/'lab-root-preservation.json');exact=check([x for x in roots if x['path'] not in append]);assert len(roots)==124 and exact==120
lab_roots=['labs/105-speech-recognition','labs/106-speech-generation','labs/143-reference-voice','labs/153-beat-preservation']
index=subprocess.check_output(['git','ls-files','-s','-z','--',*lab_roots],cwd=R)
assert index==(D/'old-lab-index.bin').read_bytes()
diff=subprocess.check_output(['git','diff','--name-only','-z','--',*lab_roots],cwd=R).decode().split('\0')
assert set(filter(None,diff))=={x+'/README.md' for x in lab_roots}
source=read(R/'research/manifests/seed-audio-primary-v1.json');count=check(source['primary_sources']+source['derived_files']);assert count==230
locked=check(read(R/'research/seed-audio-primary-v1/check-lock.json')['files'])
excluded=set(append+['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'])
previous=check([x for x in read(R/'research/seed-video-formal-v1/formal-lock.json')['files'] if x['path'] not in excluded]);assert previous==33
rel='docs/.vitepress/theme/index.js';raw=(R/rel).read_bytes()
extra=''.join("\n    app.component('"+n+"', defineAsyncComponent(() => import('./components/"+n+".vue')))" for n in ['ContextSpeechLab','InterpretationCommitLab','SpeechRewardLab']).encode()
assert raw.count(extra)==1 and raw.replace(extra,b'')==(D/'before'/rel).read_bytes()
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
out={'passed':True,'source_records_rehashed':count,'source_check_files_rehashed':locked,'previous_formal_exact':previous,'old_lab_root_files':124,'old_lab_root_exact':120,'old_lab_READMEs_append_only':4,'old_lab_tracked_index_records':len(index.split(b'\0'))-1,'old_lab_other_tracked_worktree_changes':0,'ignored_weights_rehashed':False,'existing_entrances_append_only':append,'theme_registration_only':True,'upstream_snapshots_untracked':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
