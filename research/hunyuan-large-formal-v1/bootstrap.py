from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='0a1d95091c59b1c09ee783c5e5a33aea8e279b10';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md','docs/zh-cn/course/09-modern-architectures/scaling-laws.md','docs/zh-cn/course/06-transformer/causal-attention.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/expert-cache-lab-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Hunyuan Large three formal pages,two interactions,portable assets andlocalacceptance','formal_content_before':316,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
