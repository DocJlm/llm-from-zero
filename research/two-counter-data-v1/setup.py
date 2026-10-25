from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='122772380892b2d99cb6841b2429bd4a42fe0899'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    target=D/'before'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,target)
shutil.copyfile(R/'research/seed-oss-primary-v1/run-command.py',D/'run-command.py')
(R/'labs/158-two-counter').mkdir(exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Lab158 data, independent scoring, token accounting, scripted budget controls and portable verification; no neural training'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
