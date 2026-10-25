from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='d1ac704e62e1a6704199592e7e9bfc5b815d2774'
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/hunyuan-mt-primary-v1/run-command.py',D/'run-command.py')
(D/'notes').mkdir();(D/'start.json').write_text(json.dumps({'parent_commit':'d1ac704e62e1a6704199592e7e9bfc5b815d2774','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active','scope':'Adopted scoring and training code; offline protocol counterexamples; update translation candidates'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('setup complete')
