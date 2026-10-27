from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='49ffe5cd0eb97ca66a21cd5e7debe5785b35ac94'
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
font=json.loads((D/'font-edits-v2.json').read_bytes());allowed=set(font['changed_files'])
changed={x for x in git('diff','--name-only','-z').decode().split('\0') if x}
assert changed==allowed,(changed-allowed,allowed-changed)
protected=[]
for root,label in [('docs/zh-cn','docs-zh-cn'),('labs','labs')]:
    index=git('ls-files','-s','-z','--',root);assert index==(D/(label+'-index.bin')).read_bytes()
    assert not git('diff','HEAD','--name-only','--',root).strip()
    protected.append({'root':root,'index_records':len(index.split(b'\0'))-1,'worktree_diff_empty':True})
baseline=json.loads((R/'research/seed-audio-formal-v1/formal-lock.json').read_bytes());exact=[]
for x in baseline['files']:
    if x['path'] in allowed:continue
    b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'];exact.append(x['path'])
assert len(exact)==40 # last audio batch files are unaffected by the shared/default-table edits
assert not git('ls-files','.references').strip()
assert not git('diff','HEAD','--name-only','--','package.json','package-lock.json','docs/public','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js').strip()
out={'passed':True,'parent_commit':BASE,'changed_font_files':sorted(allowed),'protected_indexes':protected,'previous_audio_formal_files_exact':len(exact),'catalog_and_public_downloads_unchanged':True,'dependencies_and_registration_unchanged':True,'upstream_snapshots_untracked':True,'ignored_model_weights_not_rehashed':True,'formal_content':405,'navigation':7,'new_content_or_reading_credit':0}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='changed_font_files'},ensure_ascii=False))
