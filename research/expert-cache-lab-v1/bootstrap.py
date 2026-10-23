from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='4795c6cc6477a8f7eb859d4b0e87c143d4c5cc53';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
assert {p.name for p in (R/'labs/145-expert-cache').iterdir()}=={'.gitignore','common.py','codec.py','dataset.py','build-data.py','routing.py'},'Only known files created by this turn may exist'
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-code-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Lab145 original data,causal routing,owner KV,training/recovery/evaluation andportablepackage','formal_content':316,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
