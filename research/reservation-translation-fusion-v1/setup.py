from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='929e6adde335baf80927f190f5c52afd2dd1942d'
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/156-reservation-translation/README.md','labs/156-reservation-translation/RUN_GUIDE.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/reservation-translation-run-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active','scope':'four neural candidates, input-only selection and learned fusion, before PTQ'},indent=2)+'\n',encoding='utf8',newline='\n')
print('setup complete')
