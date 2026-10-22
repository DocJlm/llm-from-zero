from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/prefix-lab-v1';L=R/'labs/138-prefix-requests'
assert not D.exists() and not L.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='2e3a693be0fb4bc21a65052432bd59fe4c85a74b'
D.mkdir();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
old=R/'labs/137-cispo-weights';rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(old.rglob('*')) if p.is_file()]
(D/'lab137-before.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for name in ['task_data.py','requirements-cpu.txt','LICENSE.md']:(L/name).write_bytes((old/name).read_bytes())
original=R/'research/minimax-m2-primary-v1/check-forge.py';s=original.read_text(encoding='utf8').replace("'command':[sys.executable,*sys.argv]","'command':sys.orig_argv")
(L/'run.py').write_text(s,encoding='utf8',newline='\n')
(L/'training-design.md').write_bytes((R/'research/minimax-m2-code-v1/experiment-design.md').read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Portable Lab138 request contracts,queue/prefix arithmetic,ancestor attention,loss/gradient/update/restore checks and completeCPU-to8GPU design','formal_content_before':300,'navigation_before':7,'new_agents':0,'lab137_files':len(rows),'copied_math_source_sha256':hashlib.sha256(original.read_bytes()).hexdigest()},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared portable Lab138 and preservation snapshots')
