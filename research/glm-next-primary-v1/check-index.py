"""Compare staged blobs to exact on-disk bytes; the resulting index report excludes itself."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
staged=[x.decode('utf-8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
index={}
for entry in git('ls-files','-s','-z').split(b'\0'):
 if not entry:continue
 meta,name=entry.split(b'\t',1);mode,sha,stage=meta.decode().split();index[name.decode('utf-8')]=(sha,stage)
allowed=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/acquire-glm-next-primary-v1.py','research/fetch-glm-next-companions-v1.py','research/glm-next-primary-acceptance-v1.json',
 'research/manifests/glm-next-primary-v1.json','research/reading/glm-next-primary-files-v1.jsonl',
 'research/reading/glm-next-primary-pages-v1.jsonl','research/reading/glm-next-primary-v1.md']
rows=[]
for name in staged:
 assert name in allowed or name.startswith(('labs/132-bebop-rejection/','research/glm-next-primary-v1/')),name
 assert not name.startswith('.references/')
 p=R/name;b=p.read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert index[name]==(blob,'0'),name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'index_matches_disk':True})
report={'staged_paths_verified':len(rows),'proof_excludes_itself':True,'files':rows,'upstream_snapshots_staged':False}
(R/'research/glm-next-primary-index-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'staged_paths_verified':len(rows),'index_matches_disk':True}))
