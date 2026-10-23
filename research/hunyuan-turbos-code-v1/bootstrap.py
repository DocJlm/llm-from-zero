from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-code-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='9a3aea1725e5389f06c6740d3237b1ad0811694b'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
C.mkdir(parents=True,exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(R/'research/hunyuan-turbos-primary-v1/run-command.py',D/'run-command.py')
old=R/'.references/selective-state/repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0'
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(old.rglob('*')) if p.is_file()]
assert len(rows)==65
(D/'historical-source-lock.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'goal':'active','scope':'Mamba2 adopted source and bounded CPU contracts for Lab147; reuse previous full paper reading and Lab51 without new full-paper credit','formal_content':323,'navigation':7,'historical_commit':'8ffd905c91d207f5c0cc84fc2a2fb748655094f0','new_agents':0},indent=2)+'\n',encoding='utf8')
print(parent,len(rows))
