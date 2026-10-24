from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='7812f87f7d6d0231ce187c4649aa137a544986d5';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-hy4-formal-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Bounded HY2 original-source gap; HunyuanVision and OCR primary material identity, actual reading and mechanism-specific teaching/design','formal_content':333,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
