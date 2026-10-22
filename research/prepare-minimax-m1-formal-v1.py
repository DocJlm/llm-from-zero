from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m1-formal-v1';assert not D.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='cef1d80ace51aa3a826b9a9bcd6aa002affd46f7';D.mkdir()
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax01.md','docs/zh-cn/course/11-reinforcement/ppo-clipping.md','docs/zh-cn/course/11-reinforcement/group-relative-objectives.md']
for name in names:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','formal_content_before':297,'navigation_before':7,'new_agents':0,'skills':['frontend-design','playwright'],'design':'Preserve book workbench style. Show probability/gradient distinctions and per-question length weights with original accessible interactions; no new site framework.'},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('prepared M1 formal integration')
