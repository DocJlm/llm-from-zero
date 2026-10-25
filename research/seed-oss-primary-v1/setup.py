from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='ac880faf08bcad7c60799e385872e49eb627bcc8'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-formal-v1/run-command.py',D/'run-command.py')
(R/'.references/seed-oss-primary-v1').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active',
 'started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Seed-OSS model card, pinned HF configs/template/budget code and adopted CPU checks; no36B weights'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
