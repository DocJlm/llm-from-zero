from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m3-primary-v1';C=R/'.references/minimax-m3-primary-v1';assert not D.exists() and not C.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='00b34bcd5d68007d8d3029dcdd619d9b0b35982d';assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip();D.mkdir();C.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'M3/M3.1 fixedprimarysource reading,MSApaper/code/evaluation boundaries andoriginal experimentdesign;noweights/GPUcost','formal_content':305,'navigation':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared M3 primary reading')
