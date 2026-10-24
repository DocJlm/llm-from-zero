from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='4c8d6dd28f307b7bd76f40d9e38a869ce4672c08';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
untracked=[p.decode() for p in subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).split(b'\0') if p];assert all(p.startswith('research/faithful-cells-recovery-v1/') for p in untracked)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','.gitignore']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'before/lab-core').mkdir(parents=True)
for name in ['README.md','training-design.md']:shutil.copyfile(L/name,D/'before/lab-core'/name)
shutil.copyfile(R/'research/faithful-cells-core-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Lab150 complete CPU training/draft, generation recovery, independent scoring, isolation and full portable workflow','formal_content':333,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
p=R/'.gitignore';p.write_bytes(p.read_bytes()+b'labs/150-faithful-cells/**/*.pt*\n');print(head)
(D/'bootstrap-initial-failure.json').write_text(json.dumps({'exit_code':1,'exception':'AssertionError','cause':'Initial clean-tree assertion included the newly created bootstrap itself','source_preserved':'bootstrap-initial.py','repair':'Check tracked tree and explicitly allow only this new research directory','workspace_changes_before_failure':False},indent=2)+'\n',encoding='utf8')
