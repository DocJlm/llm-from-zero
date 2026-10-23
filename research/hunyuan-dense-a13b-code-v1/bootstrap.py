from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';P=R/'research/hunyuan-dense-a13b-intake-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='26d4d65bb03157196919a84df892a50ab85b91de';assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip();assert not C.exists();C.mkdir(parents=True)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
shutil.copyfile(P/'run-command.py',D/'run-command.py')
source=R/'.venv-dense/Lib/site-packages/transformers';rows=[]
for family in ['hunyuan_v1_dense','hunyuan_v1_moe']:
 for p in (source/'models'/family).glob('*.py'):
  target=C/'transformers4.57.3'/p.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target);rows.append({'path':target.relative_to(R).as_posix(),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'lines':len(target.read_text(encoding='utf8').splitlines()),'status':'not_read','source':'installed transformers4.57.3'})
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Adopted Dense/MoE/legacy source and necessary small CPU contracts; Lab146 implementation follows','formal_content_before':319,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8')
(D/'local-source-inventory.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print(json.dumps(rows,indent=2))
