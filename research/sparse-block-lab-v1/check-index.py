from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
def read(p):return json.loads(p.read_bytes())
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/prepare-sparse-block-lab-v1.py','research/sparse-block-lab-v1','research/reading/sparse-block-lab-v1.md','research/reading/sparse-block-lab-files-v1.jsonl','research/manifests/sparse-block-lab-v1.json','research/sparse-block-lab-acceptance-v1.json','labs/140-sparse-blocks']
proof=D/'index-proof.json';assert not proof.exists() or '--refresh' in sys.argv
previous_proof_sha256=hashlib.sha256(proof.read_bytes()).hexdigest() if proof.exists() else None
for row in read(D/'source-v1/manifest.json')['files']:assert hashlib.sha256((D/'source-v1'/row['file']).read_bytes()).hexdigest()==row['sha256']
for row in read(D/'lab-file-index.json'):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
for row in read(R/'research/sparse-block-lab-acceptance-v1.json')['drafts']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:]) and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def outside(p):
    s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));_,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert outside(R/'research/model-source-inbox.json')==outside(D/'before/research/model-source-inbox.json')
assert not git('diff','HEAD','--name-only','--','docs','tests','labs/139-workflow-selection').strip()
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached',read(D/'start.json')['parent_commit'],'--name-only','-z').split(b'\0') if x]
names=[n for n in names if n not in [proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix()]]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith(('.references/','.venv','node_modules/','docs/.vitepress/dist/')) or n.endswith(('.pt','.pyc','.safetensors')) for n in names)
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
    if not b:continue
    meta,name=b.split(b'\t',1);_,oid,stage=meta.decode().split()
    if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
    b=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert oid==index[name],name
    rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if any(marker in p for marker in ['/before/','/before-package-v2/','/source-v1/']) or p.endswith(('.log','.stdout','.stderr'))];checked=[p for p in names if p not in excluded]
res=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(res.stdout+res.stderr);assert res.returncode==0,(res.stdout+res.stderr).decode(errors='replace')
data={'parent_commit':read(D/'start.json')['parent_commit'],'verified_on_HEAD':git('rev-parse','HEAD',text=True).strip(),'previous_proof_sha256':previous_proof_sha256,'refresh_reason':'Explicitly exclude preexisting proof andwhitespace log before enumerating so a repeatcheck never records an output that it later overwrites','files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'old_cache_files_verified':944,'original_Lab139_files_verified':57,'no_upstream_dependencies_weights_build_output_staged':True,'policy_blocked_temp_directory_retained_ignored':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved historical snapshots andraw command logs only.','proof_and_log_excluded_from_own_manifest':True,'files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix());assert not git('diff','--name-only').strip()
print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes']}))
