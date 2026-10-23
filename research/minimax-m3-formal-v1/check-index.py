from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
def read(p):return json.loads(p.read_bytes())
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/prepare-minimax-m3-formal-v1.py','research/minimax-m3-formal-v1','research/reading/minimax-m3-formal-v1.md','research/manifests/minimax-m3-formal-v1.json','research/minimax-m3-formal-acceptance-v1.json','output/playwright/minimax-m3-formal','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/SparseBlocksLab.vue','docs/.vitepress/theme/components/ProbabilityMergeLab.vue','docs/.vitepress/theme/utils/sparse-blocks.mjs','tests/sparse-blocks.test.mjs','docs/public/labs/140-sparse-blocks','docs/zh-cn/models/minimax-m3.md','docs/zh-cn/papers/minimax-msa.md','docs/zh-cn/labs/sparse-blocks.md','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-m2-followups.md','docs/zh-cn/course/06-transformer/causal-attention.md','docs/zh-cn/course/12-training-systems/flash-attention.md','docs/zh-cn/labs/workflow-selection.md']
proof=D/'index-proof.json';assert not proof.exists() or '--refresh' in sys.argv
for row in read(D/'final-source-lock.json')+read(D/'visual-review.json')['files']:
    assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:]) and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def outside(p):
    s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));_,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert outside(R/'research/model-source-inbox.json')==outside(D/'before/research/model-source-inbox.json')
assert not git('diff','HEAD','--name-only','--','labs').strip()
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached',read(D/'start.json')['parent_commit'],'--name-only','-z').split(b'\0') if x]
names=[n for n in names if n not in [proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix()]]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith(('.references/','.venv','node_modules/','docs/.vitepress/dist/')) or n.endswith(('.pt','.pyc','.safetensors')) for n in names)
index={}
for block in git('ls-files','-s','-z').split(b'\0'):
    if not block:continue
    meta,name=block.split(b'\t',1);_,oid,stage=meta.decode().split()
    if name.decode() in names:assert stage=='0';index[name.decode()]=oid
rows=[]
for name in names:
    raw=(R/name).read_bytes();oid=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert oid==index[name],name
    rows.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':oid})
excluded=[p for p in names if '/before/' in p or p.endswith(('.log','.stdout','.stderr'))];checked=[p for p in names if p not in excluded]
res=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked],cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(res.stdout+res.stderr);assert res.returncode==0,(res.stdout+res.stderr).decode(errors='replace')
data={'parent_commit':read(D/'start.json')['parent_commit'],'files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'old_cache_files_verified':946,'original_Lab140_files_verified':36,'no_upstream_dependencies_weights_build_output_staged':True,'proof_and_log_excluded_from_own_manifest':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved historical snapshots and raw command logs only.','files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix())
assert not git('diff','--name-only').strip()
print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes']}))
