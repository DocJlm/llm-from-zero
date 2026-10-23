from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='3ef6366c741d223bb1e37e286208c4a5a4c7f9d4';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-m3.md','docs/zh-cn/papers/minimax-m1-cispo.md','docs/zh-cn/course/11-reinforcement/answer-verifiers.md']
for name in paths:
 q=D/'before'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/proof-population-online-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'MaxProof and Lab144 formal pages,two original interactions,downloads and bounded local acceptance','formal_content_before':314,'navigation_before':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
