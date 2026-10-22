from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
staged=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
index={}
for e in git('ls-files','-s','-z').split(b'\0'):
 if not e:continue
 meta,name=e.split(b'\t',1);mode,blob,stage=meta.decode().split();index[name.decode()]=(blob,stage)
allowed=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/glm53-primary-v1/model-candidate.md','research/acquire-glm53-pipeline-v1.py',
 'research/manifests/glm53-pipeline-v1.json','research/reading/glm53-pipeline-v1.md',
 'research/reading/glm53-pipeline-files-v1.jsonl','research/glm53-pipeline-acceptance-v1.json']
rows=[]
for name in staged:
 assert name in allowed or name.startswith('research/glm53-pipeline-v1/'),name
 b=(R/name).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert index[name]==(blob,'0'),name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'index_matches_disk':True})
out=R/'research/glm53-pipeline-index-v1.json';assert not out.exists()
out.write_bytes((json.dumps({'files':rows,'staged_paths_verified':len(rows),'proof_excludes_itself':True,
 'upstream_snapshots_dependencies_and_tokenizer_staged':False},ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'verified':len(rows),'bytes':sum(r['bytes'] for r in rows)}))
