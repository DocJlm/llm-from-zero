"""Index only this intake's changed files before the private backup commit."""
import hashlib
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
output=root/'research/tinystories-intake-index-v1.json'
assert not output.exists()
allowed_files={
    'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json',
    'research/check-tinystories-candidates-v1.mjs','research/check-tinystories-intake-v1.py',
    'research/check-tinystories-metadata-v1.py','research/finish-tinystories-intake-v1.py',
    'research/prepare-tinystories-lab-v1.py','research/index-tinystories-intake-v1.py',
    'research/manifests/tinystories-implementation-v1.json','research/manifests/tinystories-model-metadata-v1.json',
    'research/manifests/tinystories-paper-v2.json','research/reading/tinystories-model-metadata-v1.jsonl',
    'research/reading/tinystories-paper-v2-pages.jsonl','research/reading/tinystories-primary-v1.md',
    'research/tinystories-intake-acceptance-v1.json'}
allowed_prefixes=('labs/125-tinystories-audit/','research/tinystories-intake-v1/')
status=subprocess.check_output(['git','status','--porcelain=v1','-z','-uall'],cwd=root)
records=[]
for entry in status.split(b'\0'):
    if not entry:continue
    state=entry[:2].decode('ascii')
    name=entry[3:].decode('utf-8')
    assert name in allowed_files or name.startswith(allowed_prefixes),name
    assert state in ['??',' M'],(state,name)
    data=(root/name).read_bytes()
    records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
                    'git_blob_sha1':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()})
changed=subprocess.check_output(['git','diff','--name-only'],cwd=root).decode('utf-8').splitlines()
assert set(changed)=={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json'}
report={'scope':'all intended changed/new files except this self-referential index; cache snapshots stay ignored',
        'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
        'files':records,'indexed_files':len(records),'bytes':sum(r['bytes'] for r in records),
        'existing_tracked_paths_modified':sorted(changed)}
output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='files'},ensure_ascii=False))
