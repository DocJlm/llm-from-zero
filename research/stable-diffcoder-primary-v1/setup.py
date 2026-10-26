from pathlib import Path
import json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;base='ef1c398778e3f0ea7f9a1d35c6fdecbe29e547bc'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dst=D/'before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(R/rel,dst)
for name in ['run-command.py','append-reading.py']:shutil.copyfile(R/'research/seed-code-primary-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'parent_commit':base,'previous_goal_turn':'progress','goal':'active','formal_content':380,'navigation':7,'scope':'Stable-DiffCoder fixed report and adopted implementation; Cola identity already known but full reading remains separate','stable_commit':'ece1ffb526ee44fb6c9f212a8ef118d204cb9145','stable_paper':'2601.15892v2','cola_paper':'2605.06548v1','reading_credit_at_start':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
