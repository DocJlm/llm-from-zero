from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='e724f10fe7509438eb1634071550dd7294a014b3'
assert not (D/'start.json').exists()
for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
for name in ['acquire.py','run-command.py']:
 s=(R/'research/minimax-music3-primary-v1'/name).read_text(encoding='utf8').replace('minimax-music3-primary-v1','minimax-speech-primary-v1').replace('8*1024*1024','16*1024*1024');(D/name).write_text(s,encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','formal_content':312,'navigation':7,'scope':'Speech original architecture report,selected release and evaluation source reading,teaching and experiment design','new_agents':0,'MaxProof':'next separate primary-reading batch'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Speech primary batch initialized;original maintenance bytes preserved')
