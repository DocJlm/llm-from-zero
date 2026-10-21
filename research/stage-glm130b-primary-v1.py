"""Index and stage the explicit GLM-130B primary-reading/draft/CPU batch."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1]
run=lambda args:subprocess.check_output(['git',*args],cwd=R)
prefixes=('research/glm130b-primary-v1/','labs/127-glm130b-gradient-shrink/')
exact={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/acquire-glm130b-primary-v1.py','research/fetch-glm130b-companions-v1.py','research/check-glm130b-gradient-v1.py','research/check-glm130b-primary-v1.py',
 'research/check-glm130b-candidate-v1.mjs','research/finalize-glm130b-primary-v1.py','research/stage-glm130b-primary-v1.py',
 'research/glm130b-primary-acceptance-v1.json','research/reading/glm130b-primary-v1.md','research/reading/glm130b-primary-files-v1.jsonl',
 'research/reading/glm130b-v2-pages.jsonl','research/manifests/glm130b-primary-v1.json'}
names=[]
for item in run(['status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
    if not item:continue
    status=item[:2].decode();name=item[3:].decode('utf-8')
    assert status in {' M','??'},(status,name)
    assert name in exact or name.startswith(prefixes),name
    assert '__pycache__' not in name and not name.endswith('.pyc'),name
    names.append(name)
index='research/glm130b-primary-index-v1.json';assert names and index not in names
def record(name):
    b=(R/name).read_bytes()
    return {'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
entries=[record(n) for n in sorted(names)]
data={'parent_commit':run(['rev-parse','HEAD']).decode().strip(),'scope':'all intended checkpoint changes except this self-referential index; upstream snapshots and model/data payloads excluded','files':entries}
(R/index).write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
subprocess.run(['git','-c','core.autocrlf=false','add','--',*sorted(names),index],cwd=R,check=True)
staged={}
for item in run(['ls-files','-s','-z']).split(b'\0'):
    if item:
        header,path=item.split(b'\t',1);staged[path.decode('utf-8')]=header.split()[1].decode()
for row in entries:assert staged[row['path']]==row['git_blob_sha1'],row['path']
assert staged[index]==record(index)['git_blob_sha1']
assert set(run(['diff','--cached','--name-only','-z']).decode('utf-8').strip('\0').split('\0'))==set(names)|{index}
assert not run(['diff','--name-only'])
assert not run(['ls-files','--','.references/'])
print(json.dumps({'indexed_files':len(entries),'staged_files':len(entries)+1,'disk_and_staged_identity_match':True,'upstream_cache_excluded':True}))
