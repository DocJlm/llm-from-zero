from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='7fd3a6b4ed282f17806face52785f8c048430015'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/hunyuan-large.md','docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md','docs/zh-cn/course/06-transformer/causal-attention.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/mode-boundaries-lab-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'goal':'active','scope':'Dense/A13B/paper/Lab146 four formal pages; two interactions and private local acceptance','formal_content_before':319,'navigation':7,'upstream_downloads':0,'model_execution':0,'new_agents':0},indent=2)+'\n',encoding='utf8')
print(parent)
