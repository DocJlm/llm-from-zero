from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax-m3-formal-v1';assert not D.exists();assert not (R/'output/playwright/minimax-m3-formal').exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='075e6db958832d884dd3b68b6e404f2db94cc382'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip();D.mkdir();(R/'output/playwright/minimax-m3-formal').mkdir()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']
paths += ['docs/zh-cn/'+x for x in ['models/index.md','papers/index.md','labs/index.md','models/minimax-m2-followups.md','course/06-transformer/causal-attention.md','course/12-training-systems/flash-attention.md','labs/workflow-selection.md']]
for name in paths:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'labs/140-sparse-blocks').rglob('*')) if p.is_file()]
assert len(rows)==36
(D/'lab140-before.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','formal_before':305,'navigation':7,'scope':'M3/MSA/Lab140 formalcontent,twowidgets,downloads andlocalVitePress browseracceptance','new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared M3 formal integration')
