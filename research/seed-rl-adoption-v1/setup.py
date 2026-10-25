from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='8ba0552d6b74daede8ae3c1f4d57cb0d7dc509c2'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-intake-v1/run-command.py',D/'run-command.py')
(R/'.references/seed-rl-adoption-v1').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'scope':'Reuse verified DAPO/system reading, read adopted VAPO definitions, implement independent warehouse-route data/scoring and exact baselines'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
