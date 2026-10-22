from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax01-primary-v1';C=R/'.references/minimax01-primary-v1'
D.mkdir(exist_ok=False);C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
start={'date':'2026-10-23','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'previous_goal_turn':'progress',
 'scope':'MiniMax-01 fixed primary report and adopted release code, truthful reading; later MiniMax family remains required',
 'formal_content_before':294,'navigation_before':7,'new_agents':0,'B_audio_confirmation_retained':True}
(D/'start.json').write_bytes((json.dumps(start,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(start))
