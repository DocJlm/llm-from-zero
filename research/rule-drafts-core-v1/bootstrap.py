from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='e2452ac209ba8fdb97a4bd9c1049ddc6306e1e29'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not L.exists();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:
 shutil.copyfile(R/'research/hunyuan-hy3-integration-v1'/name,D/name)
shutil.copyfile(D/'experiment-design.md',L/'training-design.md')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Original Lab148 core: data, independent oracle, byte protocol, four main layers and one MTP, causal/gradient/cache contracts and portable core','formal_content':327,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
