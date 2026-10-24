from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='f0b39687610f029e8405919a148d824a744f6b4e';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not L.exists();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:shutil.copyfile(R/'research/hunyuan-hy4-code-v1'/name,D/name)
shutil.copyfile(D/'experiment-design.md',L/'training-design.md')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Original Lab149 core: archive data/independent oracle, byte protocol, MLA/sparse index reuse/iHC and KL, causal gradient/cache checks and portable core','formal_content':330,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
