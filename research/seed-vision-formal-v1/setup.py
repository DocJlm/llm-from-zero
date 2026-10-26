from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='98b4ce5d13c536a28a2249d139c41d394a3ddfe1'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/zh-cn/course/16-multimodal/unified-multimodal.md',
 'docs/zh-cn/course/16-multimodal/video-time-evidence.md','docs/zh-cn/labs/unified-multimodal.md',
 'labs/113-unified-multimodal/README.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
rows=[]
for p in sorted((R/'labs/113-unified-multimodal').rglob('*')):
    if p.is_file():
        b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
for name,obj in [('lab113-preservation.json',rows),('start.json',{'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active',
 'scope':'three formal Seed vision pages, two original interactions, standalone Lab113 companion and local acceptance',
 'formal_before':386,'navigation':7,'new_source_reading_credit':0,'new_agents':0})]:
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-vision-code-v1/run-command.py').read_bytes())
print(json.dumps({'baseline':BASE,'protected_Lab113_files':len(rows),'before_files':len(paths)}))
