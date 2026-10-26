from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='5aa95f3534049ef094e684c92171283f0ce2e2e4'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/zh-cn/course/11-reinforcement/answer-verifiers.md','docs/zh-cn/course/11-reinforcement/test-time-compute.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
rows=[]
for rel in ['labs/63-answer-verifiers','labs/64-test-time-selection']:
    for p in sorted((R/rel).rglob('*')):
        if p.is_file():rows.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'lab-preservation.json').open('x',encoding='utf-8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-prover-companion-v1/run-command.py').read_bytes())
with (D/'start.json').open('x',encoding='utf-8') as f:json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active','scope':'two original proof/ledger interactions, three formal pages and local browser acceptance','formal_before':383,'navigation':7,'new_reading_credit':0,'new_agents':0},f,indent=2);f.write('\n')
print('Preserved lab files:',len(rows))
