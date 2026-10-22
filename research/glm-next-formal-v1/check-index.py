"""Verify each staged blob is the exact file; keep upstream snapshots out."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
staged=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
index={}
for entry in git('ls-files','-s','-z').split(b'\0'):
 if not entry:continue
 meta,name=entry.split(b'\t',1);mode,sha,stage=meta.decode().split();index[name.decode()]=(sha,stage)
allowed=['HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/components/IndexReuseLab.vue','docs/.vitepress/theme/components/RejectionSamplingLab.vue','docs/.vitepress/theme/utils/index-reuse.mjs','docs/.vitepress/theme/utils/rejection-sampling.mjs',
 'docs/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy.md','docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md','docs/zh-cn/course/13-inference-deployment/speculative-decoding.md',
 'docs/zh-cn/labs/index.md','docs/zh-cn/models/glm5.md','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md',
 'docs/zh-cn/labs/bebop-rejection.md','docs/zh-cn/models/glm51-glm52.md','docs/zh-cn/papers/bebop.md',
 'research/acquire-indexcache-primary-v1.py','research/check-glm-next-formal-v1.mjs','research/check-glm-next-package-v1.py','research/finalize-glm-next-formal-v1.py','research/glm-next-formal-acceptance-v1.json',
 'research/integrate-glm-next-formal-v1.py','research/package-glm-next-v1.py','research/manifests/indexcache-primary-v1.json','research/reading/indexcache-primary-v1.md','research/reading/indexcache-v1-pages.jsonl','research/reading/glm-next-formal-v1.md',
 'tests/index-reuse.test.mjs','tests/rejection-sampling.test.mjs']
prefixes=('research/glm-next-formal-v1/','docs/public/labs/132-bebop-rejection/','output/playwright/glm-next-formal/')
rows=[]
for name in staged:
 assert name in allowed or name.startswith(prefixes),name
 assert not name.startswith('.references/')
 b=(R/name).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert index[name]==(blob,'0'),name
 rows.append({'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'index_matches_disk':True})
report={'staged_paths_verified':len(rows),'proof_excludes_itself':True,'files':rows,'upstream_snapshots_staged':False}
p=R/'research/glm-next-formal-index-v1.json'
p.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'staged_paths_verified':len(rows),'bytes':sum(x['bytes'] for x in rows),'index_matches_disk':True}))
