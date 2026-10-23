from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-followups-formal-v1';assert not D.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='61777bb3501fada2f14420f28418ce2007d3e773';assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip();D.mkdir()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p for p in ['models/index.md','labs/index.md','models/minimax-m2.md','papers/minimax-m2-forge.md','labs/prefix-requests.md']]
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Formal followup model andLab139 pages,two original widgets,downloads andlocalacceptance','formal_before':303,'navigation_before':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'lab139-before.json').write_text(json.dumps([{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'labs/139-workflow-selection').rglob('*')) if p.is_file()],ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared formal followups')
