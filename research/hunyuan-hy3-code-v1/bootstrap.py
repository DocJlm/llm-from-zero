from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-code-v1'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert head=='b07c8349360e9bf8febddf9fdd2c79364266911b'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:
 shutil.copyfile(R/'research/hunyuan-hy3-primary-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Pinned Hy3 adopted implementation, tokenizer and MTP source contracts; refine original Lab148 design without installing dependencies or loading upstream weights','formal_content':327,'navigation':7,'new_agents':0,'runtime':{'python':'3.13.7','torch':'2.9.1+cpu','numpy':'2.3.5','transformers':'4.57.3','tokenizers':'0.22.1','jinja2':'3.1.6'}},indent=2)+'\n',encoding='utf8')
print(head)
