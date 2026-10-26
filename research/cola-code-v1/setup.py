from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='5a8f19f489275c1c30d3cd6cb5f4f4e1886f1cc3'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dst=D/'before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(R/rel,dst)
for name in ['run-command.py','append-reading.py']:shutil.copyfile(R/'research/cola-primary-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active',
    'formal_content':381,'navigation':7,'paper_reading':'research/reading/cola-primary-v1.md',
    'repository_commit':'7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c',
    'new_paper_credit':0,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Cola code stage initialized from clean 5a8f19f4.')
