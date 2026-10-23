from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='7b0202be484fd6ebbde2581e74d8f1451edd653f';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/maxproof-formal-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'MiniMax scope reconciliation andHunyuan fixed primary intake/reading','formal_content_before':316,'navigation_before':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
print(parent)
