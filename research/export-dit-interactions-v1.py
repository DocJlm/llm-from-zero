"""Export selected frozen Lab110 shape budgets and evidence identities for the browser."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/.vitepress/theme/data/dit-examples.json'
assert not OUT.exists()
LAB = 'labs/110-diffusion-transformer/'


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


layout = json.loads((ROOT / LAB / 'b-layout-v1.json').read_bytes())
ids = ['D64-L4-P2', 'D64-L4-P1', 'D64-L4-P4', 'D32-L2-P2', 'D64-L8-P2', 'D128-L4-P2', 'U32-LAT']
models = []
for name in ids:
    row = next(m for m in layout['models'] if m['id'] == name)
    models.append({'id': name, 'family': row['family'], 'config': row['config'],
                   'parameters': row['layout']['trainable_parameters'], 'fixed': row['layout']['fixed_state_values'],
                   'MACs': row['layout']['principal_forward_macs_per_sample']})
sources = [ident(p) for p in [LAB+'b-layout-v1.json', LAB+'b-plan-v1.json', LAB+'d-resources-v1.json',
            LAB+'results/a-foundations-v1.json', 'research/dit-components-check-v1.json',
            'research/dit-gradient-cfg-check-v1.json', 'research/dit-budget-check-v1.json', 'research/dit-answers-check-v1.json']]
OUT.write_bytes((json.dumps({'scope':'frozen source identities and declared model budgets; no new model run',
                           'models':models,'sources':sources},ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'models_exported':len(models),'source_files':len(sources),'output':ident(OUT.relative_to(ROOT).as_posix())}))
