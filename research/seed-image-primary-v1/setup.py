from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='7d8ad62315f84dcdd95e1394abdefc5913d01dc2'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
with (D/'start.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
      'scope':'Seedream and SeedEdit fixed primary reports, release history and actual reading',
      'formal_content':389,'navigation':7,'model_calls':0,'new_agents':0,
      'inherited_open_gates':['one unreproduced hydration warning','whole-book performance','remaining content and reading','public first-edition acceptance']},f,indent=2);f.write('\n')
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-vision-formal-v1/run-command.py').read_bytes())
print('baseline verified and four maintenance snapshots preserved')
