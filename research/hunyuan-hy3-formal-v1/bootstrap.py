from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='d3271be84fb4a062189f4bb15a00d4dfefde4347';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/hunyuan-turbos.md','docs/zh-cn/course/09-modern-architectures/multi-token-prediction.md','docs/zh-cn/course/13-inference-deployment/speculative-decoding.md','docs/zh-cn/labs/state-budget.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/rule-drafts-recovery-v1/run-command.py',D/'run-command.py')
for name in ['model-candidate.md','paper-candidate.md']:shutil.copyfile(R/'research/rule-drafts-recovery-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'goal':'active','previous_goal_turn':'progress','scope':'Hy3 model/paper/Lab148 three formal pages, two interactions, complete download and local acceptance','formal_content_before':327,'navigation':7,'new_agents':0,'model_execution':0,'upstream_model_downloads':0},indent=2)+'\n',encoding='utf8');print(head)
