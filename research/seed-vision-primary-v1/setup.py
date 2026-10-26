from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='31e5de1b5feac896f0eb971a2c3bdad8dc598653'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
state=subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).splitlines()
assert state==['?? research/seed-vision-primary-v1/'],state
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
for name in ['run-command.py','append-reading.py']:
    with (D/name).open('xb') as f:f.write((R/'research/seed-prover-search-v1'/name).read_bytes())
source=(R/'research/seed-prover-search-v1/read-ranges.py').read_text('utf-8').replace('seed-prover-search-v1','seed-vision-primary-v1')
with (D/'read-ranges.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
with (D/'start.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active','scope':'Seed1.5-VL v1 and BAGEL v3 primary reports, selected official text and fixed repository/model identities','formal_content':386,'navigation':7,'initial_full_paper_credit':0,'new_agents':0},f,indent=2);f.write('\n')
print('Checkpoint initialized at',BASE)
