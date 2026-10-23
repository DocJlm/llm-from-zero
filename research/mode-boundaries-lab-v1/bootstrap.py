from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b3701db6ce34d7f7195805dd89b2c0f8157ed02a';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not L.exists();L.mkdir(parents=True)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-dense-a13b-code-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Original Lab146 data,byte protocol,causal no-drop model,training and generation recovery,evaluation and portable package','formal_content':319,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
