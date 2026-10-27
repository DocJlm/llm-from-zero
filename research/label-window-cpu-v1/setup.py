from pathlib import Path
import hashlib, json, subprocess
R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent
def git(*a): return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
base=git('rev-parse','HEAD').decode().strip()
assert base=='3a59e4d7bc932318288268b551f6d3fa07e5d464'
assert not git('diff','HEAD','--name-only').strip()
files=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in files:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
indexes=[]
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
    b=git('ls-files','-s','-z','--',rel)
    with (D/(name+'-index.bin')).open('xb') as f:f.write(b)
    indexes.append({'name':name,'path':rel,'records':len(b.rstrip(b'\0').split(b'\0')),'sha256':hashlib.sha256(b).hexdigest()})
obj={'parent_commit':base,'date':'2026-10-27','before_files':files,'indexes':indexes,'goal_status':'active','scope':'Original standalone Lab160 CPU companion and complete retained neural/GPU design; formal pages follow separately','new_reading_credit':0}
with (D/'start.json').open('x',encoding='utf8') as f:json.dump(obj,f,indent=2);f.write('\n')
print(json.dumps(obj))
