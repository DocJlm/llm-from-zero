"""Check all six hand-written recovery steps against CPU PyTorch autograd in float64."""
import json
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'labs/178-label-channel-pruning'
sys.path.insert(0,str(LAB))
from run import experiment

torch.set_num_threads(1)
data = json.loads((LAB/'labels.json').read_bytes())
reference = experiment(data)
tensor = lambda x: torch.tensor(x, dtype=torch.float64, device='cpu')
up,down = tensor(data['up']),tensor(data['down'])
train,test = tensor(data['recovery']),tensor(data['validation'])


def logits(x,u,v):
    return F.linear(F.relu(F.linear(x,u)).square(),v)


def loss(model, teacher):
    return F.kl_div(model.log_softmax(-1),teacher.softmax(-1),reduction='batchmean')


with torch.no_grad():
    teacher_train = logits(train,up,down)
    teacher_test = logits(test,up,down)
    for key,cases in data['calibration'].items():
        means = F.relu(F.linear(tensor(cases),up)).square().mean(0)
        assert sorted(means.topk(2).indices.tolist()) == reference['calibration'][key]['keep']
rows = []
for row in reference['candidates']:
    keep = row['keep']
    u = up[keep,:]
    v = down[:,keep].clone().requires_grad_()
    before = loss(logits(train,u,v),teacher_train)
    before.backward()
    assert v.grad.shape == (3,2)
    with torch.no_grad():
        updated = v-data['learning_rate']*v.grad
        observed = dict(recovery_kl_before=before.item(),
                        recovery_kl_after=loss(logits(train,u,updated),teacher_train).item(),
                        validation_kl_before=loss(logits(test,u,v),teacher_test).item(),
                        validation_kl_after=loss(logits(test,u,updated),teacher_test).item())
        error = max(abs(observed[k]-row[k]) for k in observed)
        assert error < 1e-12,(keep,error)
        rows.append(dict(keep=keep,max_absolute_error=error,**observed))
result = dict(torch_version=torch.__version__,device='cpu',dtype='float64',threads=1,compared_losses=4*len(rows),rows=rows)
(HERE/'torch-replay.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result['torch_version'],result['compared_losses'],max(r['max_absolute_error'] for r in rows))
