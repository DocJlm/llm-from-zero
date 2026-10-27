from pathlib import Path
import hashlib, json, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
base='1c20bac5053d63b9ae262fcfd51647ccce8d296a'
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','HEAD','--name-only').strip()
files=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in files:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
indexes=[]
for label,path in [('docs','docs/zh-cn'),('labs','labs')]:
    b=git('ls-files','-s','-z','--',path)
    with (D/(label+'-index.bin')).open('xb') as f:f.write(b)
    indexes.append({'label':label,'path':path,'records':len(b.rstrip(b'\0').split(b'\0')),'sha256':hashlib.sha256(b).hexdigest()})
obj={'date':'2026-10-27','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':files,'indexes':indexes,
 'scope':'Pinned early Mistral/Mixtral inference paths and model metadata; adopted code reading, bounded CPU diagnostics, and explicit remaining formal work.',
 'repository':'mistralai/mistral-inference',
 'commits':{'mistral7b-release':'85448190c8cecaa746e6153020fc7f80bc65b160','mixtral-initial-support':'eb3d6c271eedd52a30e9d2125c959b97a36d9f72'},
 'selection_note':'7B latest commit on 2023-09-27. Initial Mixtral merge on 2023-12-12, one day after its release blog and before the 2024-01-08 report; not asserted to be training code.',
 'new_paper_reading_credit':0,'Datawhale_credit':0,'new_agents':0,'formal_content_before':409,'navigation':7,'public_release':False}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'commits':obj['commits'],'indexes':indexes}))
