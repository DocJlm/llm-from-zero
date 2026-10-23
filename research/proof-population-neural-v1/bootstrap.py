from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='975a7500dc1c01f8932e8279e486b826765ded1b'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','labs/144-proof-population/README.md','labs/144-proof-population/training-design.md']:
 p=R/name;q=D/'before'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
shutil.copyfile(R/'research/proof-population-core-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Lab144 neural training and bounded diagnostics; formal integration and other book scope remain','new_agents':0},indent=2)+'\n',encoding='utf8')
print(parent)
