from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m2-formal-v1';assert not D.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='6bed9942887f74d76d64c57a5f4130c624aea837';D.mkdir()
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-m1.md','docs/zh-cn/papers/minimax-m1-cispo.md','docs/zh-cn/labs/cispo-weights.md']
for name in names:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
rows=[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'labs/138-prefix-requests').rglob('*')) if p.is_file()]
(D/'lab138-before.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','formal_content_before':300,'navigation_before':7,'new_agents':0,'skills':['frontend-design','playwright'],'design':'Preserve book typography andworkbench styling. Annotated queue/task cards andper-request prefix/loss ledger,teal/ochre/text labels,keyboard and320px support;no newframework.'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(R/'output/playwright/minimax-m2-formal/v1').mkdir(parents=True,exist_ok=True)
for name in ['run-command.py','pw.py']:
 s=(R/'research/minimax-m1-formal-v1'/name).read_text(encoding='utf8').replace('minimaxm1formal','minimaxm2formal')
 (D/name).write_text(s,encoding='utf8')
print('prepared M2 formal integration')
