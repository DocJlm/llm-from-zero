from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
staged=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
index={}
for e in git('ls-files','-s','-z').split(b'\0'):
 if not e:continue
 meta,name=e.split(b'\t',1);mode,blob,stage=meta.decode().split();index[name.decode()]=(blob,stage)
allowed=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/first-edition-remaining-20261021.md','research/acquire-mhc-primary-v1.py',
 'research/mhc-primary-acceptance-v1.json','research/manifests/mhc-primary-v1.json',
 'research/reading/mhc-v2-pages.jsonl','research/reading/mhc-primary-v1.md',
 'research/glm53-primary-v1/model-candidate.md']
rows=[]
for name in staged:
 assert name in allowed or name.startswith(('research/mhc-primary-v1/','labs/135-mhc-mixing/')),name
 b=(R/name).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert index[name]==(blob,'0'),name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'index_matches_disk':True})
p=R/'research/mhc-primary-index-v1.json';assert not p.exists()
p.write_bytes((json.dumps({'files':rows,'staged_paths_verified':len(rows),'proof_excludes_itself':True,
 'upstream_snapshots_staged':False},ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'verified':len(rows),'bytes':sum(r['bytes'] for r in rows)}))
