from pathlib import Path
import json,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='0a7f702227a29fa282701a9217d792cb45a9f794'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
assert not (R/'labs/151-preserve-edits').exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/name).read_bytes())
record={'date':'2026-10-24','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':'0a7f702227a29fa282701a9217d792cb45a9f794','previous_goal_turn':'progress','goal':'active','scope':'Lab151 original condition-editing full design, data and small model core','formal_content':337,'navigation':7,'new_agents':0,'weights':0,'new_dependencies':0,'GPU':0,'inference_APIs':0,'fees':0}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
(D/'run-command.py').write_bytes((R/'research/hunyuan-image-code-v1/run-command.py').read_bytes())
print(record)
