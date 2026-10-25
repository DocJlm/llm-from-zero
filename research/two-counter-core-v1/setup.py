from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='afa077609f0bffab6caf54db3b69975dec3ae521'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/158-two-counter/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/two-counter-data-v1/run-command.py',D/'run-command.py')
(R/'.references/two-counter-core-v1').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Lab158 original decoder, SFT conditioning, CPU diagnostic/resume and input-only inference; full training/GPU remain design'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
