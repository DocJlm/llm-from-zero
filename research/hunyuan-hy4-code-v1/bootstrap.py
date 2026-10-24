from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-code-v1'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='eb1be8596f6d3b7345120ee8ec024a612e69228b';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-hy4-primary-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Read fixed Hy4 adopted implementation; small CPU operator, tokenizer and necessary protocol checks; refine candidates and original Lab149 design','formal_content':330,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
print(head)
