from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='1a8489b3d98ac94dd76b175cf61f13f64eda460c'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md',
 'research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/zh-cn/models/seed-vision.md','docs/zh-cn/papers/bagel.md','docs/zh-cn/labs/preserve-edits.md',
 'docs/zh-cn/labs/unified-multimodal.md','labs/151-preserve-edits/README.md','labs/113-unified-multimodal/README.md']
for rel in paths:
    dest=D/'before'/rel;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write((R/rel).read_bytes())
rows=[]
for lab in ['151-preserve-edits','113-unified-multimodal']:
    for p in sorted((R/'labs'/lab).rglob('*')):
        if p.is_file():
            b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
for name,obj in [('lab-preservation.json',rows),('start.json',{'parent_commit':BASE,'previous_goal_turn':'progress',
 'goal_status':'active','formal_before':389,'navigation':7,'new_paper_credit':0,'new_Datawhale_credit':0,
 'scope':'five formal pages, two original interactions, independent CPU companion and complete incremental experiment design'})]:
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-image-support-v1/run-command.py').read_bytes())
print(json.dumps({'baseline':BASE,'protected_lab_files':len(rows),'before_files':len(paths)}))
