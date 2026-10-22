from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/minimax01-vision-v1'
assert not D.exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='94da8880cc6190e3a9cf6c5fa946b227d1d617c8'
assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()=='?? research/prepare-minimax01-vision-v1.py'
D.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
rows=json.loads((R/'research/minimax01-primary-v1/cache-file-index.json').read_bytes())
for x in rows:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
(D/'start.json').write_text(json.dumps({'parent':'94da8880cc6190e3a9cf6c5fa946b227d1d617c8','goal':'active','previous_goal_turn':'progress','previous_progress':'44-file text-code research batch committed and privately pushed; HEAD/remote/visibility reverified','cache_files_unchanged':len(rows),'new_agents':0,'scope':'fixed VL preprocessing, feature packing and merge; CPU geometry/processor/token checks; production model/GPU not promised'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared vision batch')
