from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/indexpool-lab-v1';D.mkdir(exist_ok=True)
assert not (D/'start.json').exists() and not (D/'before').exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json',
             'research/first-edition-remaining-20261021.md','research/glm53-primary-v1/model-candidate.md',
             'research/glm53-primary-v1/experiment-design.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
metadata={'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 'date':'2026-10-23','scope':'original Lab133 selection and learnable pool gate','goal_status':'active'}
(D/'start.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
print(json.dumps(metadata))
