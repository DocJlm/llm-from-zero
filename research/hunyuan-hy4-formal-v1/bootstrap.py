from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='bacb92b53fe847d30c68b633fb41b6dae2d184da';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/hunyuan-hy3.md','docs/zh-cn/course/06-transformer/causal-attention.md','docs/zh-cn/course/09-modern-architectures/latent-attention.md','docs/zh-cn/labs/rule-drafts.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md']:shutil.copyfile(R/'research/index-reuse-recovery-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'goal':'active','previous_goal_turn':'progress','scope':'Hy4 three formal pages, two interactions, complete download and local acceptance','formal_content_before':330,'navigation':7,'new_agents':0,'model_execution':0,'upstream_model_downloads':0},indent=2)+'\n',encoding='utf8');print(head)
