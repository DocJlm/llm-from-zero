from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
scope=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/first-edition-remaining-20261021.md','research/glm53-primary-v1/model-candidate.md',
 'research/prepare-glm53-formal-v1.py','research/glm53-formal-v1','research/reading/glm53-formal-v1.md',
 'research/glm53-formal-acceptance-v1.json','output/playwright/glm53-formal',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/branch-labs.css',
 'docs/.vitepress/theme/components/IndexPoolLab.vue','docs/.vitepress/theme/components/ActionCreditLab.vue',
 'docs/.vitepress/theme/components/MhcMixingLab.vue','docs/.vitepress/theme/utils/index-pool.mjs',
 'docs/.vitepress/theme/utils/action-credit.mjs','docs/.vitepress/theme/utils/mhc-mixing.mjs',
 'docs/zh-cn/models/glm53.md','docs/zh-cn/models/glm51-glm52.md','docs/zh-cn/papers/sao.md',
 'docs/zh-cn/papers/mhc.md','docs/zh-cn/labs/index-pool.md','docs/zh-cn/labs/sao-credit.md',
 'docs/zh-cn/labs/mhc-mixing.md','docs/public/labs/133-index-pool','docs/public/labs/134-sao-credit',
 'docs/public/labs/135-mhc-mixing','tests/fixtures/glm53-branch-ui.json','tests/glm53-branch-interactions.test.mjs']
proof=D/'index-proof.json';assert not proof.exists()
for row in json.loads((D/'original-labs-lock.json').read_bytes())+json.loads((D/'final-source-lock.json').read_bytes()):
 assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
git('-c','core.autocrlf=false','add','--',*scope)
names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert names
for name in names:assert any(name==p or name.startswith(p+'/') for p in scope),name
index={}
for b in git('ls-files','-s','-z').split(b'\0'):
 if not b:continue
 meta,name=b.split(b'\t',1);mode,oid,stage=meta.decode().split()
 if name.decode() in names:assert stage=='0';index[name.decode()]={'mode':mode,'sha1':oid}
rows=[]
for name in names:
 b=(R/name).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert blob==index[name]['sha1'],name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob})
skip=[p for p in names if '/before/' in p or '/before-question-fix/' in p or p.endswith(('.log','.svg'))]
checked=[p for p in names if p not in skip]
cmd=['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*checked]
run=subprocess.run(cmd,cwd=R,capture_output=True)
(D/'index-whitespace.log').write_bytes(run.stdout+run.stderr)
assert run.returncode==0,(run.stdout+run.stderr).decode(errors='replace')
data={'parent_commit':git('rev-parse','HEAD',text=True).strip(),'staged_files_before_proof':len(rows),
 'staged_bytes_before_proof':sum(r['bytes'] for r in rows),'index_sha1_matches_disk_bytes':True,
 'one_index_enumeration':True,'original_37_lab_files_unchanged':True,'final_source_lock_unchanged':True,
 'whitespace_checked_paths':len(checked),'whitespace_excluded_paths':skip,
 'exclusion_reason':'Unmodified before snapshots, raw command logs and generated SVG retain original bytes.',
 'proof_and_whitespace_log_excluded_from_own_manifest':True,'files':rows}
proof.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
git('-c','core.autocrlf=false','add','--',proof.relative_to(R).as_posix(),(D/'index-whitespace.log').relative_to(R).as_posix())
assert not git('diff','--name-only').strip()
print(json.dumps({k:data[k] for k in ['staged_files_before_proof','staged_bytes_before_proof','index_sha1_matches_disk_bytes','whitespace_checked_paths']}))
