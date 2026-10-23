from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m2-followups-v1';C=R/'.references/minimax-m2-followups-v1';assert not (D/'start.json').exists() and not (D/'before').exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b3e6b38479bf9ce1f95466f69d9c6ac5e33c368f';assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip();D.mkdir(exist_ok=True);C.mkdir(exist_ok=True)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Independent M2.1/M2.5/M2.7 release bodies/media andpinned publiccode/template/config/license changes;source-backed comparison andoriginal bounded arithmetic/design','formal_content_before':303,'navigation_before':7,'new_agents':0,'no_weight_download_or_GPU_cost':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('prepared M2 followup research')
