from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='25a08e12b4d2b774afa099f8d1076b3743f18333';assert not (D/'start.json').exists();assert {p.name for p in L.iterdir()}=={'worlds.py','build-data.py','check-data.py'};L.mkdir(exist_ok=True)
for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
(D/'run-command.py').write_bytes((R/'research/minimax-speech-primary-v1/run-command.py').read_bytes())
(L/'common.py').write_text((R/'labs/142-music-hierarchy/common.py').read_text(encoding='utf8').replace('Lab142','Lab143'),encoding='utf8')
(L/'training-design.md').write_bytes((R/'research/minimax-speech-primary-v1/experiment-design.md').read_bytes())
(D/'model-candidate.md').write_bytes((R/'research/minimax-speech-primary-v1/model-candidate.md').read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','formal_content':312,'navigation':7,'scope':'Lab143 original data,reference conditioning,latent density models,complete training entries andportable boundedchecks','new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Lab143 initialized;original research preserved')
