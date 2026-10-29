from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
M=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert not git('status','--porcelain').strip() or not git('diff','HEAD','--name-only').strip()
assert not any(p.name.startswith('163-') for p in (R/'labs').iterdir())
parent=git('rev-parse','HEAD').decode().strip();assert parent=='ff32149ffcf1f08ba861102408c9fbecad9b601a'
for rel in M:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
for label,rel in [('docs','docs/zh-cn'),('labs','labs')]:
    (D/(label+'-index.bin')).write_bytes(git('ls-files','-s','-z','--',rel))
obj=dict(parent_commit=parent,date='2026-10-29',goal_status='active',previous_goal_turn='progress',
    scope='Original Lab163 full design and self-contained CPU mechanism package',before_files=M,
    prior_Mistral_source_snapshots=749,articles=419,navigation=7,prior_lab_index=67218,
    new_reading_credit=0,training_or_GPU_default=False)
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
