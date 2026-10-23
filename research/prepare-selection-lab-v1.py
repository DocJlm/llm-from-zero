from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[1];D=R/'research/selection-lab-v1';L=R/'labs/139-workflow-selection'
assert not D.exists() and not L.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='c214796705af2f3bb4470d92b2fa235f3227f5ea'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
D.mkdir();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':'2026-10-23','goal':'active','previous_goal_turn':'progress','scope':'Lab139 original data/protocol/selection layer andportable design;realmodel training remains subsequent work,not replaced byscriptedteacher','formal_content':303,'navigation':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared selection lab')
