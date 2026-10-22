from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m2-primary-v1';C=R/'.references/minimax-m2-primary-v1'
assert not C.exists() and (not D.exists() or {p.name for p in D.iterdir()}=={'acquire.py'})
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='1a03a222eb9c022fd765e2318ac8893391ec396b'
D.mkdir(exist_ok=True);C.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','previous_progress':'M1 formal pages/two interactions/download acceptance privately pushed','scope':'M2 launch versus later M2-series technical report v2, pinned adopted release materials and original checks; later versions remain individually bounded','formal_content_before':300,'navigation_before':7,'new_agents':0,'skills':['pdf']},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared MiniMax-M2 primary research')
