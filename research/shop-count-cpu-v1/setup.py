from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
base=git('rev-parse','HEAD').decode().strip();assert base=='dc30e9a74e4e94213a6fcf3ba6c83f4bea4086fd'
assert not git('diff','HEAD','--name-only').strip() and not (R/'labs/161-shop-count').exists()
files=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in files:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write((R/rel).read_bytes())
indexes=[]
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
 b=git('ls-files','-s','-z','--',rel)
 with (D/(name+'-index.bin')).open('xb') as f:f.write(b)
 indexes.append({'name':name,'path':rel,'records':len(b.rstrip(b'\0').split(b'\0')),'sha256':hashlib.sha256(b).hexdigest()})
design=R/'research/ministral3-adopted-v1/teaching-design.md'
obj={'date':'2026-10-28','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':files,'indexes':indexes,
 'lab':'labs/161-shop-count','original_design_sha256':hashlib.sha256(design.read_bytes()).hexdigest(),'formal_content_before':413,'navigation':7}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
