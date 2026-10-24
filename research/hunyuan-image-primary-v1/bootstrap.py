from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='804d1ae8c57920511d9e0b81cdd29be19caa20fe'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-ocr-formal-v1/run-command.py',D/'run-command.py')
with (D/'start.json').open('x',encoding='utf8') as f:
    json.dump({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Hunyuan image generation primary reading and version/architecture/evaluation evidence, original teaching adoption','formal_content':337,'navigation':7,'new_agents':0,'new_dependencies':0,'weights':0,'fees':0},f,ensure_ascii=False,indent=2);f.write('\n')
print({'parent':head,'formal_unchanged':337})
