from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax01-formal-v1';assert not D.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='80e5540a5efa16fdc23d154303b7e84500650436'
assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()=='?? research/prepare-minimax01-formal-v1.py'
D.mkdir()
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/course/09-modern-architectures/linear-attention-and-state.md','docs/zh-cn/course/09-modern-architectures/hybrid-attention.md']
for name in names:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'parent':parent,'goal':'active','previous_goal_turn':'progress','previous_progress':'Lab136 and strict adapter/design/package completed and privately pushed','formal_before':294,'navigation_before':7,'new_agents':0,'skills':['frontend-design','playwright'],'design':'Continue existing book typography and blue/neutral workbench; explicit state decomposition and image-grid budget diagram; no site redesign'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared formal integration')
