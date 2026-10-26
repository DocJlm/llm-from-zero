from pathlib import Path
import json, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='61681316a5289c03c26a52c8120022904d486e6d'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dst=D/'before'/name;dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('xb') as f:f.write((R/name).read_bytes())
for name in ['run-command.py','append-reading.py']:
    with (D/name).open('xb') as f:f.write((R/'research/seed-prover-primary-v1'/name).read_bytes())
src=(R/'research/seed-prover-primary-v1/read-ranges.py').read_text('utf-8').replace('seed-prover-primary-v1','seed-prover-search-v1')
with (D/'read-ranges.py').open('x',encoding='utf-8',newline='\n') as f:f.write(src)
with (D/'start.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'parent_commit':'61681316a5289c03c26a52c8120022904d486e6d','previous_goal_turn':'progress',
 'goal':'active','scope':'BFS-Prover v3, Delta-Prover v1 and BFS-Prover-V2 v2 primary reports plus adopted search mechanisms',
 'formal_content':383,'navigation':7,'initial_full_paper_credit':0,'new_agents':0},f,indent=2);f.write('\n')
