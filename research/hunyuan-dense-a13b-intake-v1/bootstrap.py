from pathlib import Path
import subprocess,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b225e54d47ebc40dea2fafe6605cdb91107b1681';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not C.exists();C.mkdir(parents=True)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-large-formal-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Early/modern Dense version lineage and A13B primary report reading,candidates andexperimentdesign','formal_content_before':319,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(parent)
