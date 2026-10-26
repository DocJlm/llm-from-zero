from pathlib import Path
import json,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='b377ad5b7ae1ff112796ff147a4ed8dbf01cae37'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-code-primary-v1/run-command.py',D/'run-command.py')
obj={'parent_commit':base,'previous_goal_turn':'progress','goal':'active','formal_content':377,'navigation':7,'new_reading_credit':0,'source_manifest':'research/manifests/seed-code-primary-v1.json','source_manifest_sha256':hashlib.sha256((R/'research/manifests/seed-code-primary-v1.json').read_bytes()).hexdigest(),'scope':'three complete candidates and independent standard-library companion; no neural training'}
(D/'start.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
