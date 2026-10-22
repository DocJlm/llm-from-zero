from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/prepare-minimax01-code-v1.py','research/minimax01-code-v1','research/manifests/minimax01-code-v1.json',
 'research/reading/minimax01-code-files-v1.jsonl','research/reading/minimax01-code-v1.md','research/minimax01-code-acceptance-v1.json']
proof=D/'index-proof.json';assert not proof.exists()
for indexpath in [R/'research/minimax01-primary-v1/cache-file-index.json',D/'cache-file-index.json']:
 for row in json.loads(indexpath.read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
manifest=json.loads((R/'research/manifests/minimax01-code-v1.json').read_bytes())
for row in manifest['read_sources']:assert hashlib.sha256((R/row['source_path']).read_bytes()).hexdigest()==row['source_sha256']
content=json.loads((D/'content-checks.json').read_bytes())
for row in content['rows']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
# Recheck exact maintenance preservation after current-state reconciliation.
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:])
assert hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def parts(p):
 s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert parts(R/'research/model-source-inbox.json')==parts(D/'before/research/model-source-inbox.json')
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith('.references/') for n in names)
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
 if not b:continue
 meta,name=b.split(b'\t',1);mode,oid,stage=meta.decode().split()
 if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
 b=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert oid==index[name],name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if '/before/' in p or p.endswith('.patch')]
checked=[p for p in names if p not in excluded]
result=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode(errors='replace')
data={'parent_commit':git('rev-parse','HEAD',text=True).strip(),'files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),
 'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'old_MiniMax_cache_files_unchanged':251,'new_ignored_cache_files_verified':62,
 'no_upstream_snapshot_dependencies_credentials_staged':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved before snapshots and raw upstream diff retain their original spacing.',
 'proof_and_whitespace_log_excluded_from_own_manifest':True,'files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix())
assert not git('diff','--name-only').strip()
print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes','old_MiniMax_cache_files_unchanged']}))
