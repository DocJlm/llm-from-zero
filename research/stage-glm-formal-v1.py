"""Index and stage only the explicit GLM formal-integration scope."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1]
run=lambda args:subprocess.check_output(['git',*args],cwd=R)
names=[]
for item in run(['status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
    if not item:continue
    status=item[:2].decode();name=item[3:].decode('utf-8');assert status in {' M','??','A ','M '},(status,name);names.append(name)
prefixes=('research/glm-formal-v1/','output/playwright/glm-formal/','docs/public/labs/126-glm-blank-infilling/')
exact={'HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/data/glm-blank-case.json','docs/.vitepress/theme/utils/glm-infilling.mjs',
 'docs/.vitepress/theme/components/GlmInfillingLab.vue','docs/zh-cn/course/06-transformer/causal-attention.md','docs/zh-cn/course/14-evaluation-reliability/interpreting-perplexity.md',
 'docs/zh-cn/papers/index.md','docs/zh-cn/papers/glm.md','docs/zh-cn/papers/tinystories.md','docs/zh-cn/labs/index.md','docs/zh-cn/labs/glm-blank-infilling.md',
 'labs/126-glm-blank-infilling/README.md','tests/glm-infilling.test.mjs','research/reading/glm-formal-v1.md','research/glm-formal-acceptance-v1.json',
 'research/prepare-glm-formal-v1.py','research/package-glm-v1.py','research/package-glm-v2.py','research/check-glm-package-v1.py','research/check-glm-package-v2.py',
 'research/check-glm-formal-v1.mjs','research/check-glm-formal-v2.mjs','research/finalize-glm-formal-v1.py','research/stage-glm-formal-v1.py','research/glm-formal-index-v1.json'}
assert names
for n in names:assert n in exact or n.startswith(prefixes),n
index='research/glm-formal-index-v1.json';assert index not in names
def record(n):
    b=(R/n).read_bytes();return {'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
entries=[record(n) for n in sorted(names)]
data={'parent_commit':run(['rev-parse','HEAD']).decode().strip(),'scope':'all intended changes except this self-referential index; no upstream cache or model files','files':entries}
(R/index).write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
subprocess.run(['git','-c','core.autocrlf=false','add','--',*sorted(names),index],cwd=R,check=True)
staged={}
for item in run(['ls-files','-s','-z']).split(b'\0'):
    if item:
        header,path=item.split(b'\t',1);staged[path.decode('utf-8')]=header.split()[1].decode()
for entry in entries:assert staged[entry['path']]==entry['git_blob_sha1'],entry['path']
assert staged[index]==record(index)['git_blob_sha1']
assert set(run(['diff','--cached','--name-only','-z']).decode('utf-8').strip('\0').split('\0'))==set(names)|{index}
print(json.dumps({'indexed_files':len(entries),'staged_files':len(entries)+1,'disk_and_staged_identity_match':True}))
