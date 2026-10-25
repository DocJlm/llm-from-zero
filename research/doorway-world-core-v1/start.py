from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='b0c75f9dbb3bf8770409c9a45ca83c714a151fe1'
assert not (R/'labs/155-doorway-world').exists()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/hunyuan-world-revisions-v1/run-command.py',D/'run-command.py')
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'parent_commit':parent,'previous_goal_turn':'progress',
    'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'lab_number':155,'goal':'active'},f,indent=2)
print(parent)
