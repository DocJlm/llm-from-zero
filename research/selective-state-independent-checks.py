"""Root review: fresh dimensions, final-state derivatives, and saved metadata probes."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/51-selective-state'
sys.path.insert(0, str(LAB))
import torch
import mechanisms as m
import verify_saved as verifier

OUT = ROOT / 'research/reading/selective-state-independent-results.json'
assert not OUT.exists()
torch.set_num_threads(1)
g = torch.Generator().manual_seed(5109)
shape = (3, 8, 2, 2, 4)
b, t, h, p, n = shape
def draw(s):
    return torch.randn(s, dtype=torch.float64, generator=g) / 3
v = {'X': draw((b,t,h,p)), 'a': .2+.6*torch.rand((b,t,h),dtype=torch.float64,generator=g),
     'B': draw((b,t,h,n)), 'C': draw((b,t,h,n)), 'write_gain': draw((h,n)),
     'initial_state': draw((b,h,p,n))}
meta = {'doc': [[-1,10,10,-1,10,11,11,-1],[20,20,21,21,-1,22,22,22],[-1]*8],
        'valid': [[False,True,True,False,True,True,True,False],[True,True,True,True,False,True,True,True],[False]*8],
        'initial_doc': [10,20,30]}

def direct_scalar(v):
    """Independent coordinate loops, including a fully padding member."""
    raw = {k: x.tolist() for k, x in v.items()}
    state = copy.deepcopy(raw['initial_state'])
    current = list(meta['initial_doc'])
    result = [[[[0.0]*p for _ in range(h)] for _ in range(t)] for _ in range(b)]
    for time in range(t):
        for row in range(b):
            if not meta['valid'][row][time]:
                continue
            d = meta['doc'][row][time]
            if d != current[row]:
                state[row] = [[[0.0]*n for _ in range(p)] for _ in range(h)]
                current[row] = d
            for head in range(h):
                for val in range(p):
                    for key in range(n):
                        state[row][head][val][key] = (
                            raw['a'][row][time][head]*state[row][head][val][key]
                            + raw['X'][row][time][head][val]*raw['B'][row][time][head][key]*raw['write_gain'][head][key])
                    result[row][time][head][val] = sum(state[row][head][val][key]*raw['C'][row][time][head][key] for key in range(n))
    return torch.tensor(result,dtype=torch.float64), torch.tensor(state,dtype=torch.float64)

ry, rs = direct_scalar(v)
checks = []
for fn in (m.run_recurrent, m.run_dense, m.run_chunked):
    for plan in ([3,0,2,3], [0,1,0,7,0], [1]*8):
        y, state = fn(**v, **meta, chunk_plan=plan)
        error = max(float((y-ry).abs().max()), float((state.values-rs).abs().max()))
        assert error < 1e-12
        assert torch.equal(state.values[2], v['initial_state'][2])
        # New-document first position must have no initial-state contribution.
        x = v['X'][0,5,0]
        written = x[:,None]*(v['B'][0,5,0]*v['write_gain'][0])[None,:]
        assert torch.allclose(y[0,5,0], (written*v['C'][0,5,0]).sum(-1), atol=1e-14, rtol=0)
        checks.append({'method': fn.__name__, 'plan': plan, 'output_final_max_error': error})

# The scalar author loss did not include the final state: check that independent path too.
wy, ws = draw(ry.shape), draw(rs.shape)
def scalar_loss(values):
    y, state = direct_scalar(values)
    return float((y*wy).sum() + .3*(state*ws).sum())
directions = {k: draw(x.shape) for k,x in v.items()}
directional = []
for fn in (m.run_recurrent, m.run_dense, m.run_chunked):
    leaves = {k:x.clone().requires_grad_() for k,x in v.items()}
    y, state = fn(**leaves, **meta, chunk_plan=[3,0,2,3])
    grads = dict(zip(leaves, torch.autograd.grad((y*wy).sum()+.3*(state.values*ws).sum(), tuple(leaves.values()))))
    for name in leaves:
        step = 1e-6
        plus, minus = dict(v), dict(v)
        plus[name] = v[name]+step*directions[name]
        minus[name] = v[name]-step*directions[name]
        fd = (scalar_loss(plus)-scalar_loss(minus))/(2*step)
        ad = float((grads[name]*directions[name]).sum())
        err = abs(ad-fd)
        assert err < 1e-8
        directional.append({'method': fn.__name__, 'variable':name,'derivative':ad,'scalar_finite_difference':fd,'absolute_error':err})

# A new cut after padding must not clear a document's state.
prefix, middle = m.run_chunked(**v, **meta, end=4, chunk_plan=[2,0,2])
suffix, final = m.run_dense(**v, **meta, cache=middle)
resume_error = max(float((torch.cat((prefix,suffix),dim=1)-ry).abs().max()), float((final.values-rs).abs().max()))
assert resume_error < 1e-12

# Recompute each public checksum to isolate semantic validation, not byte corruption.
probes = []
for label, mutate in (
    ('schema', lambda c: c['identity'].__setitem__('schema', 999)),
    ('core_version', lambda c: c['identity'].__setitem__('core_version', 'unrelated-core')),
    ('empty_core_source_inventory', lambda c: c['identity'].__setitem__('source_sha256', {})),
):
    with tempfile.TemporaryDirectory(prefix='lab51-review-') as tmp:
        dest = Path(tmp)/'run'
        shutil.copytree(LAB/'runs/cpu-fixed-v1', dest)
        checkpoint = json.loads((dest/'checkpoint.json').read_text(encoding='utf-8'))
        mutate(checkpoint)
        checkpoint['payload_sha256'] = verifier.digest({k: value for k,value in checkpoint.items() if k!='payload_sha256'})
        (dest/'checkpoint.json').write_text(json.dumps(checkpoint,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        hashes = json.loads((dest/'sha256.json').read_text(encoding='utf-8'))
        hashes['checkpoint.json'] = verifier.sha(dest/'checkpoint.json')
        (dest/'sha256.json').write_text(json.dumps(hashes),encoding='utf-8')
        try:
            outcome = verifier.verify(dest)
            probes.append({'field':label,'accepted':outcome['verified']})
        except ValueError as error:
            probes.append({'field':label,'accepted':False,'reason':str(error)})

result = {'scope':'Independent fresh mathematical fixture and checkpoint semantic probes, no model training or performance inference.',
          'seed':5109,'shape_b_t_h_p_n':shape,'fixture':{**{k:x.tolist() for k,x in v.items()},**meta},
          'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in LAB.glob('*.py')},
          'three_paths':checks,'directional_derivatives':directional,'resume_error':resume_error,
          'checkpoint_probes_before_repair':probes}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'max_output_error':max(x['output_final_max_error'] for x in checks),
                  'max_directional_error':max(x['absolute_error'] for x in directional),
                  'resume_error':resume_error,'probes':probes},indent=2))
