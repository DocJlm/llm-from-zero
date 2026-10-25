from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='cbceeca3c7de68ee16e71f6cdf1e699b11da5be8'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/158-two-counter/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/two-counter-core-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Lab158 fixed full plan, diagnostic reports and actual resumable neural queue; no full training/GPU'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
