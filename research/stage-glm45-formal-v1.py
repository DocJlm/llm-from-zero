"""Stage only this formal batch and verify Git blobs against disk bytes."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];run=lambda args:subprocess.check_output(['git',*args],cwd=R)
prefixes=('research/glm45-formal-v1/','output/playwright/glm45-formal/','docs/public/labs/129-glm45-reward-gradients/')
exact={'HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/data/glm45-reward-case.json','docs/.vitepress/theme/utils/glm45-reward.mjs','docs/.vitepress/theme/components/Glm45RewardLab.vue',
 'docs/zh-cn/models/index.md','docs/zh-cn/models/glm45.md','docs/zh-cn/models/chatglm-glm4.md','docs/zh-cn/papers/index.md','docs/zh-cn/papers/glm45.md','docs/zh-cn/labs/index.md','docs/zh-cn/labs/glm45-reward-gradients.md',
 'docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md','docs/zh-cn/course/11-reinforcement/group-relative-objectives.md',
 'labs/129-glm45-reward-gradients/README.md','tests/glm45-reward.test.mjs','research/reading/glm45-formal-v1.md','research/reading/glm45-primary-v1.md','research/glm45-primary-v1/paper-candidate.md',
 'research/glm45-formal-acceptance-v1.json','research/check-glm45-formal-v1.mjs','research/check-glm45-package-v1.py','research/package-glm45-v1.py','research/integrate-glm45-formal-v1.py','research/finalize-glm45-formal-v1.py','research/stage-glm45-formal-v1.py'}
names=[]
for item in run(['status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
 if not item:continue
 status=item[:2].decode();name=item[3:].decode('utf-8');assert status in {' M','??'},(status,name)
 assert name in exact or name.startswith(prefixes),name
 assert '__pycache__' not in name and not name.endswith('.pyc'),name
 names.append(name)
index='research/glm45-formal-index-v1.json';assert names and index not in names
def record(name):
 b=(R/name).read_bytes();return {'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
rows=[record(n) for n in sorted(names)];assert sum(n.endswith('.png') for n in names)==34
(R/index).write_bytes((json.dumps({'parent_commit':run(['rev-parse','HEAD']).decode().strip(),'scope':'intended formal batch excluding this self-referential index; upstream cache/dependencies/weights excluded','files':rows},ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
subprocess.run(['git','-c','core.autocrlf=false','add','--',*sorted(names),index],cwd=R,check=True)
staged={}
for item in run(['ls-files','-s','-z']).split(b'\0'):
 if item:
  header,path=item.split(b'\t',1);staged[path.decode('utf-8')]=header.split()[1].decode()
for row in rows:assert staged[row['path']]==row['git_blob_sha1'],row['path']
assert staged[index]==record(index)['git_blob_sha1']
assert set(run(['diff','--cached','--name-only','-z']).decode('utf-8').strip('\0').split('\0'))==set(names)|{index}
assert not run(['diff','--name-only']) and not run(['ls-files','--','.references/'])
print(json.dumps({'indexed_files':len(rows),'staged_files':len(rows)+1,'disk_and_staged_identity_match':True,'upstream_cache_excluded':True}))
