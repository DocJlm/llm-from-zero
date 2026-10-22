from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/lightning-lab-v1';L=R/'labs/136-lightning-state'
assert not L.exists()
assert not D.exists() or {p.name for p in D.iterdir()}=={'fetch-data.py','dataset-acquisition.json'}
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='74e7c0c13669f8c47c881b70afdd40fb5834a443'
assert set(subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).splitlines()) <= {'?? research/prepare-lightning-lab-v1.py','?? research/lightning-lab-v1/'}
D.mkdir(exist_ok=True);L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
source=R/'research/minimax01-primary-v1/check-formulas.py';raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()=='1732b9a7acd34ac410f899549e3eeea04c672f1e0d5d339882eed580e3674d37'
(L/'run.py').write_bytes(raw)
(D/'start.json').write_text(json.dumps({'parent':'74e7c0c13669f8c47c881b70afdd40fb5834a443','goal':'active','previous_goal_turn':'progress','previous_progress':'40-file VL batch privately committed and pushed, current clean local and remote reverified','lab':'labs/136-lightning-state','original_arithmetic_source_sha256':hashlib.sha256(raw).hexdigest(),'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared Lab136 from original arithmetic source')
