from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='73e0658c3fe8decdcaabba0548b55864ee987158';assert not subprocess.check_output(['git','status','--porcelain'],cwd=R).strip().replace(b'?? research/state-budget-recovery-v1/',b'').strip()
for name in ['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json','labs/147-state-budget/README.md','labs/147-state-budget/training-design.md','labs/147-state-budget/SOURCES.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/state-budget-core-v1/run-command.py',D/'run-command.py')
(L/'.gitignore').write_text('__pycache__/\n*.pt\n*.tmp\n',encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'goal':'active','previous_goal_turn':'progress','scope':'Lab147 SFT training and generation recovery, actual private-answer read isolation, independent scoring, resource design and full portable package','formal_content':323,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
