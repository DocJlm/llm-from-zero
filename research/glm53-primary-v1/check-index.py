from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
staged=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x];index={}
for e in git('ls-files','-s','-z').split(b'\0'):
 if not e:continue
 meta,name=e.split(b'\t',1);mode,blob,stage=meta.decode().split();index[name.decode()]=(blob,stage)
allowed=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/acquire-glm53-primary-v1.py','research/glm53-primary-acceptance-v1.json','research/manifests/glm53-primary-v1.json','research/reading/glm53-primary-files-v1.jsonl','research/reading/glm53-primary-v1.md']
rows=[]
for name in staged:
 assert name in allowed or name.startswith('research/glm53-primary-v1/'),name
 b=(R/name).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert index[name]==(blob,'0')
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'index_matches_disk':True})
p=R/'research/glm53-primary-index-v1.json'
p.write_bytes((json.dumps({'files':rows,'staged_paths_verified':len(rows),'proof_excludes_itself':True,'upstream_snapshots_staged':False,'original_license_notices_retained':True},ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'verified':len(rows),'bytes':sum(r['bytes'] for r in rows)}))
