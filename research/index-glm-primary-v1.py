"""Index this primary-reading batch, excluding upstream cached assets."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];out=R/'research/glm-primary-index-v1.json';assert not out.exists()
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/acquire-glm-primary-v1.py',
 'research/check-glm-candidate-v1.mjs','research/check-glm-primary-v1.py','research/finalize-glm-primary-v1.py','research/record-glm-primary-reading-v1.py',
 'research/recover-glm-primary-v1.py','research/index-glm-primary-v1.py','research/glm-primary-acceptance-v1.json','research/manifests/glm-primary-intake-v1.json',
 'research/reading/glm-primary-files-v1.jsonl','research/reading/glm-primary-intake-v1.md','research/reading/glm2021-v2-pages.jsonl'}
prefixes=('labs/126-glm-blank-infilling/','research/glm-primary-intake-v1/')
files=[]
for row in subprocess.check_output(['git','status','--porcelain=v1','-z','-uall'],cwd=R).split(b'\0'):
    if not row:continue
    status=row[:2].decode();name=row[3:].decode('utf-8')
    assert status in [' M','??'] and (name in allowed or name.startswith(prefixes)),(status,name)
    b=(R/name).read_bytes();files.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
       'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()})
changed=subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines()
assert set(changed)=={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json'}
report={'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 'scope':'all intended changes except this self-referential index; source PDF/code/model metadata stay in ignored cache',
 'files':files,'indexed_files':len(files),'bytes':sum(f['bytes'] for f in files),'existing_modified_paths':changed}
out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({k:v for k,v in report.items() if k!='files'},ensure_ascii=False))
