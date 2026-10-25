from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='e6c4ba3e570abe684f1a08196bcaee1674e06573'
files=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
       'labs/156-reservation-translation/README.md','labs/156-reservation-translation/NEURAL_GUIDE.md','labs/156-reservation-translation/reservation_train.py','labs/156-reservation-translation/train_cli.py']
for rel in files:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/reservation-translation-core-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active','scope':'chunked validation, executable budget plans, recoverable inference and stratified reports'},indent=2)+'\n',encoding='utf8',newline='\n')
print('setup complete')
