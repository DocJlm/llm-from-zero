from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='cb3012bb40ba8ae74ffdb33f0b823e905025fa17'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
            'labs/157-warehouse-route/README.md','labs/157-warehouse-route/NEURAL_GUIDE.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/warehouse-route-core-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active',
    'started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Full run plan/report, virtual events, actual prefix/version queue and filtering costs'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
