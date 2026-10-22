from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m1-primary-v1';C=R/'.references/minimax-m1-primary-v1';assert not D.exists() and not C.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='d2b17eb4d1650060a076a2899d13fd19183abce3'
D.mkdir();C.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','previous_progress':'MiniMax01 formal pages/widgets/downloads accepted within scope and privately pushed','scope':'Pinned M1/CISPO primary report, adopted release materials, arithmetic and teaching candidates; later family/full-edition scope remains','formal_content_before':297,'navigation_before':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared MiniMax-M1 primary research')
