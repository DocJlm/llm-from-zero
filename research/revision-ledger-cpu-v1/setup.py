from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert not git('status','--porcelain','--untracked-files=no').strip()
base=git('rev-parse','HEAD').decode().strip();assert base=='2cb43944c9bfbfe42c1f049c012b457e078613f8'
before=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in before:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write((R/rel).read_bytes())
indexes=[]
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
 b=git('ls-files','-s','-z','--',rel);(D/(name+'-index.bin')).write_bytes(b);indexes.append(dict(name=name,path=rel,records=b.count(b'\0'),sha256=hashlib.sha256(b).hexdigest()))
design=R/'research/mistral-general-adopted-v1/teaching-design.md'
lab=R/'labs/162-revision-ledger';lab.mkdir(exist_ok=False)
(lab/'DESIGN.md').write_bytes(design.read_bytes())
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'date':'2026-10-29','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':before,'indexes':indexes,'prior_Mistral_sources':632,'lab':'labs/162-revision-ledger','original_design_sha256':hashlib.sha256(design.read_bytes()).hexdigest(),'scope':'Complete A package, independent verification, finite controls and isolated reproducibility; B/C/D retained as design, no model training/GPU'},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'parent':base,'previous_goal_turn':'progress','lab_created':True}))
