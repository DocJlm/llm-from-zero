from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='272f60011b3018331cfbbcd9de14bec2e92111a2'
assert not (D/'start.json').exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=R/name;q=D/'before'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
shutil.copyfile(R/'research/minimax-speech-primary-v1/acquire.py',D/'acquire.py')
p=D/'acquire.py';p.write_text(p.read_text(encoding='utf8').replace('.references/minimax-speech-primary-v1','.references/maxproof-primary-v1'),encoding='utf8')
shutil.copyfile(R/'research/minimax-speech-formal-v1/run-command.py',D/'run-command.py')
record={'date':'2026-10-23','parent_commit':'272f60011b3018331cfbbcd9de14bec2e92111a2','previous_goal_turn':'progress','goal':'active','formal_content':314,'navigation':7,'scope':'MaxProof primary reading, source reconciliation, original arithmetic and complete experiment design','old_blog_state':'acquired_not_read','new_agents':0,'initial_diagnostics':[{'command':'rg broad MaxProof scan under .references','result':'Own rg PID7160 identity-checked and stopped after authoritative specific cache paths found; no files changed'},{'command':'import fitz, bs4 in .venv-resolution','result':'ModuleNotFoundError: fitz; use existing pdftotext and pdftoppm; no installation'}]}
(D/'start.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
