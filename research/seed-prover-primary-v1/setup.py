from pathlib import Path
import json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert base=='253561ffca29a1194246a0aa60e5c4e809c6c9d7'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    target=D/'before'/rel;target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();shutil.copyfile(R/rel,target)
shutil.copyfile(R/'research/cola-formal-v1/run-command.py',D/'run-command.py')
(R/'.references/seed-prover-primary-v1').mkdir(exist_ok=False)
with (D/'start.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'parent_commit':base,'previous_turn':'progress',
 'goal':'active','formal_content':383,'navigation':7,'scope':'Seed-Prover primary reports and adopted formal-proof evidence; source reading must be logged individually',
 'new_agents':0,'initial_paper_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Primary-source stage initialized; previous formal pages remain unchanged.')
