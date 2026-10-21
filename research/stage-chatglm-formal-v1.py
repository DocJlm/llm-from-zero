"""Stage explicit formal ChatGLM changes and evidence with byte-identical Git artifacts."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];run=lambda args:subprocess.check_output(['git',*args],cwd=R)
prefixes=('research/chatglm-formal-v1/','output/playwright/chatglm-formal/','output/playwright/chatglm-formal-final/','docs/public/labs/128-chatglm-context-budget/')
exact={'HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/data/chatglm-context-case.json','docs/.vitepress/theme/utils/chatglm-context.mjs','docs/.vitepress/theme/components/ChatGlmContextLab.vue',
 'docs/zh-cn/models/index.md','docs/zh-cn/models/chatglm-glm4.md','docs/zh-cn/papers/index.md','docs/zh-cn/papers/chatglm.md','docs/zh-cn/papers/glm130b.md','docs/zh-cn/labs/index.md','docs/zh-cn/labs/chatglm-context-budget.md',
 'docs/zh-cn/course/13-inference-deployment/kv-cache.md','docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md',
 'labs/128-chatglm-context-budget/README.md','tests/chatglm-context.test.mjs','research/reading/chatglm-formal-v1.md','research/chatglm-formal-acceptance-v1.json',
 'research/check-chatglm-formal-v1.mjs','research/check-chatglm-package-v1.py','research/package-chatglm-v1.py','research/summarize-chatglm-browser-v1.py','research/finalize-chatglm-formal-v1.py','research/stage-chatglm-formal-v1.py'}
names=[]
for item in run(['status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
    if not item:continue
    status=item[:2].decode();name=item[3:].decode('utf-8');assert status in {' M','??'},(status,name)
    assert name in exact or name.startswith(prefixes),name
    assert '__pycache__' not in name and not name.endswith('.pyc'),name
    names.append(name)
index='research/chatglm-formal-index-v1.json';assert names and index not in names
def record(name):
    b=(R/name).read_bytes();return {'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
rows=[record(n) for n in sorted(names)]
assert sum(n.endswith('.png') for n in names)==62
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
