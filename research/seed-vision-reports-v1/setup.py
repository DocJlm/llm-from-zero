from pathlib import Path
import json
import subprocess

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
BASE='ae74154e279af8fb283c6e4e3facd39160dd21fb'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).splitlines()==['?? research/seed-vision-reports-v1/']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
for name in ['run-command.py','append-reading.py','read-ranges.py']:
    with (D/name).open('xb') as f:f.write((R/'research/seed-vision-primary-v1'/name).read_bytes())
with (D/'start.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active',
        'scope':'Finish SeedVL missing33-66 and read BAGEL fixed report; selected official documents as needed',
        'inherited_SeedVL_read_pages':list(range(1,33))+list(range(67,78)),
        'inherited_BAGEL_read_pages':[], 'formal_content':386,'navigation':7,
        'source_cache':'.references/seed-vision-primary-v1','new_agents':0},f,ensure_ascii=False,indent=2)
    f.write('\n')
print('Initialized reports continuation at',BASE)
