from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='555ae85c37f6488e2d6a10b7a727c1985610b42c'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/155-doorway-world/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/doorway-world-assets-v1/run-command.py',D/'run-command.py')
(R/'labs/155-doorway-world/doorway_run').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active',
    'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Lab155 resumable all-object workflow, paired reports and distributed execution contract'},indent=2)+'\n',encoding='utf8')
print(parent)
