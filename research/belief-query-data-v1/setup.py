from pathlib import Path
import datetime,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert head=='e47ffcbd99565bb8ce1358d95d2db70c33c3f0e7'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-modern-primary-v1/run-command.py',D/'run-command.py')
record={'parent_commit':head,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope':'Lab159 original data, finite query protocol, independent scoring and portable standard-library reference; neural/GPU training remains design',
        'prior_design_sha256':hashlib.sha256((R/'research/seed-modern-primary-v1/experiment-design.md').read_bytes()).hexdigest()}
(D/'start.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(record)
