from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/glm53-formal-v1';D.mkdir(exist_ok=False)
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md',
       'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/glm51-glm52.md']
for name in paths:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
frozen=[]
for lab in ['133-index-pool','134-sao-credit','135-mhc-mixing']:
 for p in sorted((R/'labs'/lab).rglob('*')):
  if p.is_file():frozen.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(D/'original-labs-lock.json').write_bytes((json.dumps(frozen,ensure_ascii=False,indent=2)+'\n').encode())
start={'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'date':'2026-10-23',
 'previous_goal_turn':'progress','planned_formal_pages':['models/glm53','papers/sao','papers/mhc','labs/index-pool','labs/sao-credit','labs/mhc-mixing'],
 'scope_keeps_full_goal':True,'source_lab_files_frozen':len(frozen)}
(D/'start.json').write_bytes((json.dumps(start,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(start))
