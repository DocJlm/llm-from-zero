from pathlib import Path
import datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name;S.mkdir(exist_ok=True)
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert not git('status','--porcelain','--untracked-files=no').strip()
base=git('rev-parse','HEAD').decode().strip();assert base=='041516f5fe500d1142a4adaaec38f00cd38bbae3'
before=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in before:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write((R/rel).read_bytes())
idx=[]
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
 b=git('ls-files','-s','-z','--',rel);(D/(name+'-index.bin')).write_bytes(b);idx.append(dict(name=name,path=rel,records=b.count(b'\0'),sha256=hashlib.sha256(b).hexdigest()))
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'date':'2026-10-29','parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','before_files':before,'indexes':idx,'prior_Mistral_sources':608,'scope':'vLLM necessary model/cache/rope/EAGLE paths and mistral-common native image serialization; reuse fixed phase1 snapshots, no pretrained weights, installs, model serving, training or GPU'},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'base':base,'previous_goal_turn':'progress','indexes':idx},ensure_ascii=False))
