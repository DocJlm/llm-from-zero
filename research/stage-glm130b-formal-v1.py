"""Stage only the formal GLM-130B page/UI/package evidence scope, with exact Git byte identities."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];run=lambda args:subprocess.check_output(['git',*args],cwd=R)
prefixes=('research/glm130b-formal-v1/','output/playwright/glm130b-formal/','docs/public/labs/127-glm130b-gradient-shrink/')
exact={'HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/data/gradient-shrink-case.json','docs/.vitepress/theme/utils/gradient-shrink.mjs','docs/.vitepress/theme/components/GradientShrinkLab.vue',
 'docs/zh-cn/papers/index.md','docs/zh-cn/papers/glm.md','docs/zh-cn/papers/glm130b.md','docs/zh-cn/labs/index.md','docs/zh-cn/labs/glm130b-gradient-shrink.md',
 'docs/zh-cn/course/04-neural-networks/autograd.md','docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md','docs/zh-cn/course/08-data-pretraining/training-stability.md',
 'labs/127-glm130b-gradient-shrink/README.md','tests/gradient-shrink.test.mjs','research/reading/glm130b-formal-v1.md','research/glm130b-formal-acceptance-v1.json',
 'research/check-gradient-shrink-ui-cpu-v1.py','research/finalize-glm130b-formal-v1.py','research/stage-glm130b-formal-v1.py',
 *[f'research/{stem}-v{n}.{ext}' for stem,ext in [('check-glm130b-formal','mjs'),('check-glm130b-package','py'),('package-glm130b','py')] for n in [1,2,3]]}
names=[]
for item in run(['status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
    if not item:continue
    status=item[:2].decode();name=item[3:].decode('utf-8');assert status in {' M','??'},(status,name)
    assert name in exact or name.startswith(prefixes),name
    assert '__pycache__' not in name and not name.endswith('.pyc'),name
    names.append(name)
index='research/glm130b-formal-index-v1.json';assert names and index not in names
def record(name):
    b=(R/name).read_bytes();return {'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
rows=[record(n) for n in sorted(names)]
(R/index).write_bytes((json.dumps({'parent_commit':run(['rev-parse','HEAD']).decode().strip(),'scope':'intended formal batch excluding this self-referential index; no upstream cache/dependencies/model payload','files':rows},ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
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
