from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='e5b3333dc5c2145196b5a9f9556ee4647a6fa936';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/hunyuan-a13b.md','docs/zh-cn/course/09-modern-architectures/selective-state-spaces.md','docs/zh-cn/course/09-modern-architectures/linear-attention-and-state.md','docs/zh-cn/labs/mode-boundaries.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/state-budget-recovery-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'goal':'active','previous_goal_turn':'progress','scope':'TurboS/T1/paper/Lab147 four formal pages, two interactions, full download and local acceptance','formal_content_before':323,'navigation':7,'new_agents':0,'model_execution':0,'upstream_model_downloads':0},indent=2)+'\n',encoding='utf8')
print(head)
