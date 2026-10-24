from pathlib import Path
import subprocess,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='580efe5dd74f419a75395279d0f6387688ec2c59'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-vision-ocr-primary-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Adopted OCR image processing, spatial positions, draft training and scoring mechanisms; source-backed teaching and Lab150 design','formal_content':333,'navigation':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(parent)
