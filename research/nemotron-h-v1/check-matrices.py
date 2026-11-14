"""Check the scalar search with independently materialized causal matrices on CPU."""
from itertools import combinations
import json
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
data = json.loads((ROOT/'labs/179-strip-block-search/strips.json').read_bytes())
expected = json.loads((HERE/'strip-candidates.json').read_bytes())
torch.set_num_threads(1)


def run(xs, ids):
    x = torch.tensor(xs,dtype=torch.float64,device='cpu')
    t = torch.arange(len(xs))
    delay = t[:,None]-t[None,:]
    for i in ids:
        kind,a,b = data['blocks'][i]
        if kind=='state':
            kernel = torch.where(delay>=0, a**delay.clamp_min(0).double(),0.)
            x = x + b*(kernel@x)
        elif kind=='history':
            scores = ((x[:,None]*a)*x[None,:]).masked_fill(delay<0,float('-inf'))
            x = x + scores.softmax(dim=1)@(b*x.tanh())
        else:
            x = x+b*(a*x).tanh()
    return x


def mse(cases, ids):
    errors = [run(xs,range(6))-run(xs,ids) for xs in cases]
    return torch.cat(errors).square().mean().item()


rows = []
for keep,ref in zip(combinations(range(6),4),expected['rows'],strict=True):
    assert list(keep)==ref['keep']
    singles = [mse(data['calibration'],[k for k in range(6) if k!=i]) for i in range(6) if i not in keep]
    row = dict(keep=list(keep),proxy=sum(singles),joint_calibration_mse=mse(data['calibration'],keep),
               validation_mse=mse(data['validation'],keep))
    rows.append(row)
max_error = max(abs(a[k]-b[k]) for a,b in zip(rows,expected['rows']) for k in ('proxy','joint_calibration_mse','validation_mse'))
assert max_error<1e-12,max_error
result=dict(torch_version=torch.__version__,device='cpu',dtype='float64',comparisons=3*len(rows),max_error=max_error,rows=rows)
(HERE/'torch-matrix-replay.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result['comparisons'],max_error)
