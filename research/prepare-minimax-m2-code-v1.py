from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m2-code-v1';C=R/'.references/minimax-m2-code-v1';assert not D.exists() and not C.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='2924701b9e2911758f9617a9242779f8a52a4b3d';D.mkdir();C.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Pinned M2 remote code/config/template and adopted deployment/tool guides;23blog media;bounded CPU path checks and candidate corrections','formal_content_before':300,'navigation_before':7,'new_agents':0,'upstream_execution_planned':'Only reviewed fixed files with tiny randomized CPU config, offline;no pretrained weights/full model/GPU'},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('prepared M2 code research')
