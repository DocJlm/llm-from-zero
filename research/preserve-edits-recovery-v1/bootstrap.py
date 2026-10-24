from pathlib import Path
import subprocess,json,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='dd3ddd5b5020be3939ef2366e77c6b39b8fada4e'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','.gitignore','labs/151-preserve-edits/README.md','labs/151-preserve-edits/training-design.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/name).read_bytes())
(D/'run-command.py').write_bytes((R/'research/preserve-edits-core-v1/run-command.py').read_bytes())
x={'date':'2026-10-24','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':'dd3ddd5b5020be3939ef2366e77c6b39b8fada4e','previous_goal_turn':'progress','goal':'active','scope':'Lab151 split truth views, real CPU training, state/generation recovery, file scoring and actual reads','formal_content':337,'navigation':7,'GPU':0,'new_weights_downloads':0,'new_dependencies':0,'inference_APIs':0,'new_agents':0,'fees':0}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
p=R/'.gitignore';b=p.read_bytes();addition=b'labs/151-preserve-edits/**/*.pt*\n';assert addition.strip() not in b;p.write_bytes(b+addition)
print(x)
