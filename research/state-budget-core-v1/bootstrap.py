from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='863f1ed9f0ab7e2da41ec98ec37b4f9f23f02d64'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
L.mkdir(parents=True,exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-turbos-code-v1/run-command.py',D/'run-command.py')
text=(R/'labs/146-mode-boundaries/common.py').read_text(encoding='utf8').replace('mode-boundaries146-v2','state-budget147-v1').replace("this book's original Lab145","this book's original Labs145/146")
(L/'common.py').write_text(text,encoding='utf8',newline='\n')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'goal':'active','previous_goal_turn':'progress','scope':'Lab147 original worlds, independent interpreter, adaptive protocol, state/block foundations and necessary CPU checks; complete experiment scope retained','formal_content':323,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
print(head)
