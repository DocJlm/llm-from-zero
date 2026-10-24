from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='9a85279cfac6279952f6a757f2925de68d246e57'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not L.exists();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-ocr-integration-v1/run-command.py',D/'run-command.py')
shutil.copyfile(R/'research/hunyuan-ocr-integration-v1/experiment-design.md',D/'adopted-design-v2.md')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Original Lab150 data, independent oracle, visual-language core and draft loss, CPU diagnostics and portable core','formal_content':333,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
print(head)
