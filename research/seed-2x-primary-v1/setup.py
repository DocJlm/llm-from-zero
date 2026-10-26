from pathlib import Path
import datetime,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b6f20e8ffe9c003c5e309fbea583b464ade84740'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-adaptive-formal-v1/run-command.py',D/'run-command.py')
(R/'.references/seed-2x-primary-v1').mkdir(exist_ok=False)
cards=json.loads((R/'research/seed-modern-primary-v1/start.json').read_bytes())['cards'][1:]
for row in cards:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
with(D/'start.json').open('x',encoding='utf8',newline='\n')as f:json.dump({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope':'Seed2.0 and Seed2.1 original model-card text/figures, version-specific evaluation and original teaching adoption','prior_cached_cards':cards,'formal_content':375,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print({'parent':parent,'cards_at_start':[78,73],'reading_credit_at_start':0})
