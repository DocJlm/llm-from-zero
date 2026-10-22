from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/prepare-minimax01-primary-v1.py','research/minimax01-primary-v1','research/manifests/minimax01-primary-v1.json',
 'research/reading/minimax01-v1-pages.jsonl','research/reading/minimax01-primary-files-v1.jsonl','research/reading/minimax01-primary-v1.md',
 'research/minimax01-primary-acceptance-v1.json']
proof=D/'index-proof.json';assert not proof.exists()
for row in json.loads((D/'cache-file-index.json').read_bytes()):
 assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
study=json.loads((D/'static-study.json').read_bytes());assert hashlib.sha256((R/study['path']).read_bytes()).hexdigest()==study['sha256']
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert all(any(name==p or name.startswith(p+'/') for p in scope) for name in names)
assert not any(name.startswith('.references/') for name in names)
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
 if not b:continue
 meta,name=b.split(b'\t',1);mode,oid,stage=meta.decode().split()
 if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
 b=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert oid==index[name],name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if '/before/' in p or p.endswith('.log')]
checked=[p for p in names if p not in excluded]
p=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode(errors='replace')
data={'parent_commit':git('rev-parse','HEAD',text=True).strip(),'files_before_proof':len(rows),'bytes_before_proof':sum(r['bytes'] for r in rows),
 'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'upstream_cache_files_unchanged':251,
 'no_upstream_snapshot_dependencies_credentials_staged':True,'whitespace_excluded_paths':excluded,
 'whitespace_exclusion_reason':'Unmodified before snapshots and raw command logs preserve original bytes.',
 'proof_and_whitespace_log_excluded_from_own_manifest':True,'files':rows}
proof.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix())
assert not git('diff','--name-only').strip()
print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes','upstream_cache_files_unchanged']}))
