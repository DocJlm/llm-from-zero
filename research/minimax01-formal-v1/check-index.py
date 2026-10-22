from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'research/prepare-minimax01-formal-v1.py','research/minimax01-formal-v1','research/reading/minimax01-formal-v1.md','research/manifests/minimax01-formal-v1.json','research/minimax01-formal-acceptance-v1.json','output/playwright/minimax01-formal',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/LightningStateLab.vue','docs/.vitepress/theme/components/MiniMaxImageBudget.vue','docs/.vitepress/theme/utils/minimax01.mjs',
 'docs/zh-cn/models/minimax01.md','docs/zh-cn/papers/minimax01.md','docs/zh-cn/labs/lightning-state.md','docs/public/labs/136-lightning-state',
 'docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/course/09-modern-architectures/linear-attention-and-state.md','docs/zh-cn/course/09-modern-architectures/hybrid-attention.md',
 'tests/fixtures/minimax01-ui.json','tests/minimax01-interactions.test.mjs']
proof=D/'index-proof.json';assert not proof.exists()
for file in ['original-labs-lock.json','final-source-lock.json']:
 for row in json.loads((D/file).read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:]) and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def outside(p):
 s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));_,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert outside(R/'research/model-source-inbox.json')==outside(D/'before/research/model-source-inbox.json')
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith(('.references/','.venv')) for n in names)
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
 if not b:continue
 meta,name=b.split(b'\t',1);_,oid,stage=meta.decode().split()
 if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
 b=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert oid==index[name],name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if '/before/' in p or '/before-code-fix/' in p or p.endswith(('.log','.stdout','.stderr'))];checked=[p for p in names if p not in excluded]
res=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(res.stdout+res.stderr);assert res.returncode==0,(res.stdout+res.stderr).decode(errors='replace')
data={'parent_commit':git('rev-parse','HEAD',text=True).strip(),'files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'original_lab_files_unchanged':12,'no_upstream_snapshot_dependencies_credentials_staged':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved before snapshots and raw command output.','proof_and_log_excluded_from_own_manifest':True,'files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix())
assert not git('diff','--name-only').strip();print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes']}))
