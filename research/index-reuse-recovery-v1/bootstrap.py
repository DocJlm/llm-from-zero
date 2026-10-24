from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='7ad4ceecfd046689c223f11e91c6af81073d7394';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for name in ['HANDOFF.md','.gitignore','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['README.md','SOURCES.md','training-design.md','source-contracts.json']:
 p=D/'before/lab-core'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:shutil.copyfile(R/'research/index-reuse-core-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Lab149 full CPU training/checkpoint, generation at committed boundaries, independent scoring/actual read isolation and complete portable workflow','formal_content':330,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
