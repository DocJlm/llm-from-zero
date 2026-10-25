from pathlib import Path
import hashlib,json,shutil,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='b3c03373e487e4350e7d17b3a4884348a70b8d6d'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md',
            'research/model-source-inbox.json','labs/157-warehouse-route/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-rl-adoption-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active',
 'started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Lab157 neural SFT/PPO diagnostic, full-state recovery and standalone inference'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
