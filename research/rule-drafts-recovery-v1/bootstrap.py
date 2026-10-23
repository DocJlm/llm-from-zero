from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='0ad31a28053aad72c9a56571d51c9495a50db51c'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for name in ['HANDOFF.md','.gitignore','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['README.md','SOURCES.md','training-design.md','source-contracts.json']:
 p=D/'before/lab-core'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:
 shutil.copyfile(R/'research/rule-drafts-core-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Lab148 full CPU training, checkpoint recovery, speculative generation and pending proposal recovery, independent scoring and actual read isolation','formal_content':327,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
