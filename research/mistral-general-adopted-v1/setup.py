from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
base=git('rev-parse','HEAD').decode().strip();assert base=='6223ef008c66b3625d44d0e055662fb3b868f6d5'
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
obj={'date':'2026-10-29','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':files,'indexes':indexes,
 'scope':'Pinned general Small/Medium/Large cards, configurations, licenses and adopted implementations; no weights or training.',
 'formal_content_before':416,'navigation':7,'prior_Mistral_sources':445}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
