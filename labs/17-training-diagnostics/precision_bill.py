"""Count the tensors in one update of the nine-request classifier on CPU."""
import argparse
import json
import math

import torch
from torch.nn import functional as F

from training_diagnostics import data, make_model


def byte_count(tensors):
    return sum(t.numel() * t.element_size() for t in tensors)


def bill(model, optimizer):
    state = list(optimizer.state.values())
    return dict(parameters=byte_count(model.parameters()), buffers=byte_count(model.buffers()),
                gradients=byte_count(p.grad for p in model.parameters() if p.grad is not None),
                first_moments=byte_count(s["exp_avg"] for s in state),
                second_moments=byte_count(s["exp_avg_sq"] for s in state),
                step_counters=byte_count(s["step"] for s in state))


def rounding():
    numbers = [256., 257., 258., 70000., 2.**-25]
    result = {}
    for kind in (torch.float32, torch.float16, torch.bfloat16):
        tensor = torch.tensor(numbers, dtype=torch.float32).to(kind)
        result[str(kind)] = [v if math.isfinite(v) else str(v) for v in tensor.tolist()]
    return result


def run(use_bfloat):
    torch.set_num_threads(1)
    x, labels = data(torch.float32)
    model = make_model(torch.float32)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, foreach=False, fused=False)
    before = bill(model, optimizer)
    observed = {}
    def save_hidden(module, inputs):
        observed["hidden"] = inputs[0].detach()
    hook = model.output.register_forward_pre_hook(save_hidden)
    try:
        with torch.autocast("cpu", dtype=torch.bfloat16, enabled=use_bfloat):
            logits = model(x)
            loss = F.cross_entropy(logits, labels)
    finally:
        hook.remove()
    hidden = observed["hidden"]
    loss.backward()
    backward = bill(model, optimizer)
    optimizer.step()
    after = bill(model, optimizer)
    optimizer.zero_grad(set_to_none=True)
    cleared = bill(model, optimizer)
    return dict(torch=torch.__version__, device=str(x.device), autocast=use_bfloat, before=before,
                after_backward=backward, after_first_step=after, after_clear=cleared,
                loss=float(loss.detach()), tensors={name:dict(shape=list(t.shape),dtype=str(t.dtype),
                                                              bytes=byte_count([t]))
                for name,t in (("x",x),("labels",labels),("hidden",hidden),("logits",logits),("loss",loss))},
                roundtrip=rounding())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bf16", action="store_true", help="use CPU bfloat16 autocast for the forward pass")
    print(json.dumps(run(parser.parse_args().bf16),ensure_ascii=False,indent=2,allow_nan=False))
