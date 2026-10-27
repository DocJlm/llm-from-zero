from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='b360a956fab3ba7ea3a901fa47f34328ce9722e8'
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE and not git('diff','HEAD','--name-only').strip()
roots=['labs/154-star-surface','labs/155-doorway-world']
docs=['models/seed-vision','models/seed-image','models/seed-video','models/hunyuan-3d','models/hunyuan-world','labs/star-surface','labs/doorway-world']
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p+'.md' for p in docs]+[p+'/README.md' for p in roots]
for rel in paths:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write((R/rel).read_bytes())
with (D/'old-lab-index.bin').open('xb') as f:f.write(git('ls-files','-s','-z','--',*roots))
rows=[]
for root in roots:
 for p in sorted((R/root).iterdir()):
  if p.is_file():
   b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
for name,obj in [('lab-root-preservation.json',rows),('start.json',{'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active','date':'2026-10-27','formal_before':405,'navigation':7,'before_files':paths,'append_only_docs':docs,'Lab_roots':roots,'new_reading_credit':0,'new_agents':0,'scope':'four formal pages, two geometry interactions, standalone original CPU companion and full incremental experiment design','public_release':False})]:
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
(D/'run-command.py').write_bytes((R/'research/seed-spatial-code-v1/run-command.py').read_bytes())
print(json.dumps({'before_files':len(paths),'Lab_root_files':len(rows),'old_lab_records':len((D/'old-lab-index.bin').read_bytes().split(b'\0'))-1}))
