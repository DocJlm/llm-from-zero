"""Hold one request fixed while replacing its neighbor, then apply a row-wise residual edit."""
import json
import torch
from torch import nn
from training_diagnostics import data


def probe():
    x, _ = data()
    ln = nn.LayerNorm(3, elementwise_affine=False, eps=1e-5)
    bn = nn.BatchNorm1d(3, affine=False, track_running_stats=False, eps=1e-5).double()
    # Fixed weights make the two output projections small enough to inspect.
    up = x.new_tensor([[1,0,-1],[0,1,-1]])
    down = x.new_tensor([[.5,0],[0,.5],[-.5,-.5]])
    results=[]
    for second in (1,2):
        batch = x[[0,second]]
        norm = ln(batch)
        hidden = torch.relu(norm @ up.T)
        delta = hidden @ down.T
        output = batch + delta
        results.append(dict(ids=["t1",f"t{second+1}"], features=batch.tolist(),
                            bn=bn(batch).tolist(), ln=norm.tolist(),
                            hidden=hidden.tolist(), delta=delta.tolist(), residual=output.tolist()))
    return results


if __name__=="__main__":
    print(json.dumps(probe(),ensure_ascii=False,indent=2))
