"""Freeze this bounded source-reading/check batch; no upstream edits."""
from pathlib import Path
import hashlib, json, subprocess
R=Path(__file__).resolve().parents[1]
D=R/'research/minimax01-code-v1'
assert not D.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='8c2d43019dfca1f79751342e29fe6a5f1e38727d'
assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()=='?? research/prepare-minimax01-code-v1.py'
D.mkdir()
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in files:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
cache=json.loads((R/'research/minimax01-primary-v1/cache-file-index.json').read_bytes())
for row in cache:
 assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
(D/'start.json').write_text(json.dumps({'parent':parent,'goal':'active','previous_goal_turn':'progress','previous_progress':'49-file MiniMax report/arithmetic research batch privately committed and pushed; current source and remote main reverified','source_cache_files_verified':len(cache),'new_agents':0,'scope':'Text source remainder, exact duplicate mapping, bounded CPU attention/cache/MoE checks; full models/GPU and visual processing not yet checked'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Prepared',D,'verified',len(cache),'unchanged cached files')
