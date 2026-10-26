from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='cae2de5b0be1c40f28d6b4a0c5ea57c19bcbd4be'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/zh-cn/models/seed-adaptive.md','docs/zh-cn/papers/seed-adaptive.md','docs/zh-cn/course/17-independent-research/writing-research-reports.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copyfile(R/rel,p)
for rel in ['docs/zh-cn/models/seed-2x-agents.md','docs/zh-cn/papers/seed-2x-evidence.md','labs/124-research-reporting/seed-2x-companion-v1']:
    assert not (R/rel).exists(),rel
shutil.copyfile(R/'research/seed-21-primary-v1/run-command.py',D/'run-command.py')
locks=[]
for rel in ['research/manifests/seed-2x-primary-v1.json','research/manifests/seed-21-primary-v1.json']:
    obj=json.loads((R/rel).read_bytes());rows=obj['primary_sources']+obj['derived_files']
    for row in rows:
        assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
    locks.append({'manifest':rel,'sha256':hashlib.sha256((R/rel).read_bytes()).hexdigest(),'records':len(rows)})
(D/'start.json').write_text(json.dumps({'parent_commit':base,'previous_goal_turn':'progress','goal':'active','source_locks':locks,'before_paths':paths,'formal_content_before':375,'navigation':7,'new_full_paper_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('Source snapshots verified; original tracked changes saved; no reading credit added.')
