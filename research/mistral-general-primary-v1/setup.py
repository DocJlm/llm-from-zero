from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
base=git('rev-parse','HEAD').decode().strip();assert base=='acecbe9fcbab28342789eb3eccde523ccc380ae3'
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
obj={'date':'2026-10-28','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':files,'indexes':indexes,
 'scope':'General Mistral Small/Medium/Large primary releases, exact version identity, disclosure and adoption gaps; no new training or formal webpage credit.',
 'formal_content_before':416,'navigation':7,'no_weights_or_training':True}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
