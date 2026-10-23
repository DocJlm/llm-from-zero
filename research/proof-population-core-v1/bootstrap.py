from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='61491c9849385fe4eea98d7b5644cf919900edcf';assert not (D/'start.json').exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=R/name;q=D/'before'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
L.mkdir(exist_ok=True)
shutil.copyfile(R/'research/maxproof-outputs-v1/run-command.py',D/'run-command.py')
shutil.copyfile(R/'research/maxproof-outputs-v1/experiment-design.md',L/'training-design.md')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Lab144 standard-library exactproofkernel,640problems,ruleprovidersearch,recovery,evaluation; neuralstages remain','formal_content':314,'new_agents':0},indent=2)+'\n',encoding='utf8')
print('Lab144 core batch initialized')
