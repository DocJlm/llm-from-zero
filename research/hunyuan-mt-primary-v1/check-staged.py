from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','research/reading/hunyuan-mt-primary-v1.md','research/manifests/hunyuan-mt-primary-v1.json','research/hunyuan-mt-primary-acceptance-v1.json'}
paths=[s.decode('utf8') for s in subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R).split(b'\0') if s]
assert paths and all(s in allowed or s.startswith('research/hunyuan-mt-primary-v1/') for s in paths)
assert all(not any(x in s.split('/') for x in ['.references','.env','node_modules','.venv-resolution']) for s in paths)
for rel in paths:assert subprocess.check_output(['git','show',':'+rel],cwd=R)==(R/rel).read_bytes(),rel
for p in [R/'research/manifests/hunyuan-mt-primary-v1.json',R/'research/hunyuan-mt-primary-acceptance-v1.json']:
    data=json.loads(p.read_bytes())
    for row in data.get('evidence',[]):
        target=R/row['path'];assert target.stat().st_size==row['bytes'] and hashlib.sha256(target.read_bytes()).hexdigest()==row['sha256'],row['path']
result={'passed':True,'staged_files_at_check':len(paths),'staged_bytes':sum((R/s).stat().st_size for s in paths),'all_staged_bytes_match_worktree':True,'scope':'research batch and four maintenance files only','upstream_snapshots_or_weights_staged':False}
with (D/'staged-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
