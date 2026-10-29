from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
base=git('rev-parse','HEAD').decode().strip();assert base=='81dbb9142b0585afced05eb949f0362bfc27672f'
assert not git('diff','HEAD','--name-only').strip()
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
append=['docs/zh-cn/models/mistral-small-models.md','docs/zh-cn/course/13-inference-deployment/kv-cache.md','docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md']
extra=['docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js']
for rel in maintenance+append+extra:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write((R/rel).read_bytes())
slugs=['models/mistral-general-models','papers/mistral-general','labs/revision-ledger'];assert all(not (R/f'docs/zh-cn/{s}.md').exists() for s in slugs)
indexes=[]
for name,path in [('docs','docs/zh-cn'),('labs','labs')]:
 b=git('ls-files','-s','-z','--',path)
 with (D/(name+'-index.bin')).open('xb') as f:f.write(b)
 indexes.append({'name':name,'path':path,'records':len(b.rstrip(b'\0').split(b'\0')),'sha256':hashlib.sha256(b).hexdigest()})
obj={'parent_commit':base,'date':'2026-10-29','previous_goal_turn':'progress','goal_status':'active','maintenance':maintenance,'append_only':append,'extra_preserved':extra,'slugs':slugs,'indexes':indexes,'new_reading_credit':0,'cumulative_Mistral_sources':632,'upstream_snapshots':'reuse existing fixed sources without new read credit'}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj))
