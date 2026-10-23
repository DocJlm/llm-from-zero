from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='a078e3136a2f2de90b5ad847a0cefac2653410f9';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
C.mkdir(parents=True,exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/mode-boundaries-lab-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'previous_turn_classification':'progress','goal':'active','scope':'TurboS original report, duplicate-repository mapping, T1/HY2.0 official lineage and original hybrid/adaptive-budget experiment design; no assumed separate TurboS3 model','formal_content':323,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
