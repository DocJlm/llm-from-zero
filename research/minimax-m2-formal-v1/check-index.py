from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/prepare-minimax-m2-formal-v1.py','research/minimax-m2-formal-v1','research/reading/minimax-m2-formal-v1.md','research/manifests/minimax-m2-formal-v1.json','research/minimax-m2-formal-acceptance-v1.json','output/playwright/minimax-m2-formal','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/WindowFifoLab.vue','docs/.vitepress/theme/components/SharedPrefixLab.vue','docs/.vitepress/theme/utils/forge.mjs','docs/zh-cn/models/minimax-m2.md','docs/zh-cn/papers/minimax-m2-forge.md','docs/zh-cn/labs/prefix-requests.md','docs/public/labs/138-prefix-requests','docs/zh-cn/models/minimax-m1.md','docs/zh-cn/papers/minimax-m1-cispo.md','docs/zh-cn/labs/cispo-weights.md','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','tests/forge.test.mjs']
proof=D/'index-proof.json';assert not proof.exists()
for file in ['lab138-before.json','final-source-lock.json','published-assets.json']:
 for row in json.loads((D/file).read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
for row in json.loads((D/'visual-review.json').read_bytes())['files']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:]) and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def outside(p):
 s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));_,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert outside(R/'research/model-source-inbox.json')==outside(D/'before/research/model-source-inbox.json')
assert not git('diff','--name-only','--','labs','research/prefix-lab-v1','research/minimax-m2-primary-v1','research/minimax-m2-code-v1').strip()
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith(('.references/','.venv','node_modules/','docs/.vitepress/dist/','.playwright-cli/')) or n.endswith(('.pt','.pyc')) for n in names)
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
 if not b:continue
 meta,name=b.split(b'\t',1);_,oid,stage=meta.decode().split()
 if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
 b=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert oid==index[name],name;rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if '/before/' in p or '/before-build-v2/' in p or p.endswith(('.log','.stdout','.stderr'))];checked=[p for p in names if p not in excluded]
res=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(res.stdout+res.stderr);assert res.returncode==0,(res.stdout+res.stderr).decode(errors='replace')
data={'parent_commit':git('rev-parse','HEAD',text=True).strip(),'files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'old_cache_files_verified_in_finalization':575,'original_Lab138_files_SHA_verified':31,'no_upstream_dependencies_credentials_checkpoints_build_output_staged':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved historical before/before-build snapshots andraw command logs only.','proof_and_log_excluded_from_own_manifest':True,'files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix());assert not git('diff','--name-only').strip();print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes']}))
