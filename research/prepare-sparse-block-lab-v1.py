from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/sparse-block-lab-v1';L=R/'labs/140-sparse-blocks';C=R/'.references/minimax-msa-interface-v1'
assert not any(p.exists() for p in [D,L,C])
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b00063e9a17856fac7c660ecce687adf60fbc72f'
assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).replace('?? research/prepare-sparse-block-lab-v1.py\n','').strip()
for p in [D,L,C]:p.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','formal_content':305,'navigation':7,'new_agents':0,'scope':'Targeted MSA interface read;original sparse-block data/reference/gradient andresume lab;full training/GPU remain design'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('prepared Lab140')
