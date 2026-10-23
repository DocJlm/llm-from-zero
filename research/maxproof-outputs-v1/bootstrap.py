from pathlib import Path
import json,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/maxproof-primary-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='59e49cd57d6dc732e4699676a2fb2dfd1f09bf36';assert not (D/'start.json').exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=R/name;q=D/'before'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
for name in ['paper-candidate.md','experiment-design.md','run-command.py','check-draft.mjs']:
 raw=(P/name).read_bytes()
 if name=='check-draft.mjs':raw=raw.replace(b'research/maxproof-primary-v1',b'research/maxproof-outputs-v1')
 (D/name).write_bytes(raw)
record={'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Continue MaxProof appendixD pages34–71, distinguish reading from proof checking, improve candidate andLab144 design','new_agents':0,'formal_content':314,'source_pdf':'.references/maxproof-primary-v1/paper/paper-v1.pdf','source_pdf_sha256':hashlib.sha256((R/'.references/maxproof-primary-v1/paper/paper-v1.pdf').read_bytes()).hexdigest()}
(D/'start.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(record,ensure_ascii=False))
