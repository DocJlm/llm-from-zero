from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/minimax-h3-formal-v1','research/minimax-h3-formal-acceptance-v1.json','research/manifests/minimax-h3-formal-v1.json','research/reading/minimax-h3-formal-v1.md','output/playwright/minimax-h3-formal','docs/.vitepress/theme/components/AvReferenceLab.vue','docs/.vitepress/theme/components/AvClockLab.vue','docs/.vitepress/theme/utils/av-layout.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','tests/av-layout.test.mjs','docs/public/labs/141-av-layout','docs/zh-cn/models/minimax-h3.md','docs/zh-cn/labs/av-layout.md','docs/zh-cn/models/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-m3.md','docs/zh-cn/course/16-multimodal/video-generation.md','docs/zh-cn/course/16-multimodal/audio-inputs.md','docs/zh-cn/course/16-multimodal/flow-matching.md']
proof=D/'index-proof.json';assert not proof.exists() or '--refresh' in sys.argv
assert read(D/'finalize-v1.status.json')['exit_code']==0
for row in read(D/'final-source-lock.json')+read(D/'visual-review.json')['files']+read(R/'research/av-layout-lab-v1/lab-file-index.json'):
    assert sha(R/row['path'])==row['sha256']
assert not git('diff','HEAD','--name-only','--','labs').strip()
old=(D/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new[:i]==old[:i] and new.endswith(old[i:]) and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def outside(p):
    s=p.read_bytes().decode();a=s.rfind('{',0,s.index('"family": "MiniMax"'));_,n=json.JSONDecoder().raw_decode(s[a:]);return s[:a],s[a+n:]
assert outside(R/'research/model-source-inbox.json')==outside(D/'before/research/model-source-inbox.json')
old=(D/'before/research/first-edition-remaining-20261021.md').read_bytes();new=(R/'research/first-edition-remaining-20261021.md').read_bytes();i=old.index(b'\n')+1;assert new[:i]==old[:i] and new.endswith(old[i:])
git('-c','core.autocrlf=false','add','--',*scope)
self_excluded=[proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix()]
names=[x.decode() for x in git('diff','--cached',read(D/'start.json')['parent_commit'],'--name-only','-z').split(b'\0') if x]
names=[n for n in names if n not in self_excluded]
assert all(any(n==p or n.startswith(p+'/') for p in scope) for n in names)
assert not any(n.startswith(('.references/','.venv','node_modules/','docs/.vitepress/dist/')) or n.endswith(('.pt','.pth','.pyc','.safetensors')) for n in names)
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
data={'parent_commit':read(D/'start.json')['parent_commit'],'files_before_proof':len(rows),'bytes_before_proof':sum(x['bytes'] for x in rows),'index_sha1_matches_disk_bytes':True,'one_index_enumeration':True,'old_cache_files_verified_by_asset_check':1024,'original_Lab141_files_verified':166,'no_upstream_dependencies_weights_staged':True,'proof_and_log_excluded_from_own_manifest':True,'whitespace_excluded_paths':excluded,'whitespace_exclusion_reason':'Byte-preserved historical snapshots and raw command output only.','files':rows}
proof.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');git('-c','core.autocrlf=false','add','--',*self_excluded)
assert not git('diff','--name-only').strip() and not git('ls-files','--others','--exclude-standard').strip()
print(json.dumps({k:data[k] for k in ['files_before_proof','bytes_before_proof','index_sha1_matches_disk_bytes']}))
