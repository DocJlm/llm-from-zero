from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='5c26de35786b870023be8bff8c9cbdb9c2c1ea7c'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/hunyuan-world-formal-v1/run-command.py',D/'run-command.py')
(R/'.references/hunyuan-mt-primary-v1').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope':'Hunyuan translation primary reports, version identity, bounded adoption and original explanatory checks'},indent=2)+'\n',encoding='utf8')
print(parent)
