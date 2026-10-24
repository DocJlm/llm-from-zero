from pathlib import Path
import json,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='94777751f3e16de7237efe5e793dc575fb602c3d'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/name).read_bytes())
record={'date':'2026-10-24','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Adopted HunyuanDiT / HunyuanImage2.1 / Image3 runtime paths, necessary source reading and small CPU contracts','formal_content':337,'navigation':7,'new_agents':0,'weights':0,'new_dependencies':0,'GPU':0,'inference_APIs':0,'fees':0}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
src=R/'research/hunyuan-image-primary-v1/run-command.py'
dest=D/'run-command.py';assert not dest.exists();dest.write_bytes(src.read_bytes())
print(record)
