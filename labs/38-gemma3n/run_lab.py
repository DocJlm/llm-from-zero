"""Run original CPU arithmetic; never download or load a model."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import platform
import sys
import torch
import torch.nn.functional as F

from mechanisms import (gated_ffn, ple_prepare, ple_inject, classic_altup,
                        gemma_altup, laurel_residual, kv_capacity, causal_read)


def tensor(values):
    return torch.tensor(values, dtype=torch.float64)


def experiment():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    x = tensor([[1, -2, .5], [-.5, 1, 2]])
    gate = tensor([[.2, -.1, .3], [-.4, .2, .1], [.1, .3, -.2], [.3, -.2, .4]])
    up = tensor([[.1, .2, -.2], [.3, -.1, .2], [-.2, .4, .1], [.2, .1, .3]])
    down = tensor([[.4, -.2, .1, .3], [.1, .3, -.4, .2], [-.3, .2, .1, .4]])
    full = gated_ffn(x, gate, up, down)
    narrow = gated_ffn(x, gate, up, down, 2)
    zeroed = down.clone(); zeroed[:, 2:] = 0
    masked = gated_ffn(x, gate, up, zeroed)
    g = gate.clone().requires_grad_()
    gated_ffn(x, g, up, down, 2).square().sum().backward()
    ffn = {"D": 3, "M": 4, "m": 2, "full_output": full.tolist(), "prefix_output": narrow.tolist(),
           "prefix_mask_max_error": (narrow-masked).abs().max().item(),
           "prefix_vs_full_max_difference": (narrow-full).abs().max().item(),
           "unused_gate_gradient_max": g.grad[2:].abs().max().item(),
           "parameters_full": gate.numel()+up.numel()+down.numel(), "parameters_prefix": 3*3*2}
    ids = torch.tensor([1, 1], dtype=torch.long)
    table = torch.arange(3*2*2, dtype=torch.float64).reshape(3, 2, 2)/10
    initial = tensor([[.2, .4, -.1], [.2, .4, -.1]])
    projection = tensor([[[.3,.2,.1],[-.1,.4,.2]],[[.2,-.2,.3],[.3,.1,-.1]]])
    per_layer = ple_prepare(ids, table, initial, projection)
    routes = tensor([[[1,-2,.5],[-.5,1,2]], [[.1,.1,.1],[.1,.1,.1]]])
    injected, delta = ple_inject(routes, per_layer[:,0], tensor([[.2,.3,-.1],[-.1,.2,.4]]),
                                 tensor([[.2,.1],[-.3,.4],[.1,-.2]]), tensor([1,1,1]))
    ple = {"lookup_equal": bool(torch.equal(table[ids[0]], table[ids[1]])),
           "prepared_equal": bool(torch.equal(per_layer[0], per_layer[1])),
           "context_gated_deltas": delta.tolist(), "delta_difference": (delta[0]-delta[1]).abs().max().item(),
           "active_route_unchanged": bool(torch.equal(routes[0], injected[0])),
           "table_parameters": table.numel(), "table_shape": list(table.shape)}
    classic, prediction, activated = classic_altup(tensor([[1,2],[3,-1]]), tensor([[1,.5],[-.25,1]]),
                                                   tensor([.5,2]), lambda z: 2*z)
    states = tensor([[[1,-2,.5],[-.5,1,2]], [[.1,.2,.3],[.4,-.2,.1]]])
    router = tensor([[.4,-.2,.1],[-.3,.2,.5]])
    predictor = tensor([[.2,.1],[-.1,.3],[.4,-.2],[.1,.2]])
    corrector = tensor([[.3,-.2],[-.1,.4]])
    expensive_calls = []
    def toy_expensive(z):
        expensive_calls.append(tuple(z.shape))
        return z + torch.tanh(z)
    corrected, pred, act, coef, gains = gemma_altup(states,router,predictor,corrector,toy_expensive)
    altup = {"classic_prediction": prediction.tolist(),"classic_activated":activated.tolist(),
             "classic_output":classic.tolist(),"classic_active_equals_activated":bool(torch.equal(classic[0],activated)),
             "gemma_style_prediction_coefficients":coef.tolist(),"gemma_style_correction_gains":gains.tolist(),
             "gemma_style_output":corrected.tolist(),"routes":2,"expensive_calls":len(expensive_calls)}
    u = tensor([[.2,-.1,.3]])
    v = tensor([[.4],[-.2],[.1]])
    lr = laurel_residual(x,u,v)
    explicit = x + x @ (v@u).T
    normed = laurel_residual(x,u,v,normalized=True)
    grad_cases = {}
    for label, uz, vz in (("up_zero",False,True),("both_zero",True,True)):
        uu = (torch.zeros_like(u) if uz else u.clone()).requires_grad_()
        vv = (torch.zeros_like(v) if vz else v.clone()).requires_grad_()
        laurel_residual(x,uu,vv).square().sum().backward()
        grad_cases[label] = {"down_grad_norm":uu.grad.norm().item(),"up_grad_norm":vv.grad.norm().item()}
    laurel = {"rank":1,"D":3,"parameters_low_rank":6,"parameters_full_matrix":9,
              "factorized_explicit_max_error":(lr-explicit).abs().max().item(),
              "plain_output":lr.tolist(),"normalized_output":normed.tolist(),"initialization_gradients":grad_cases,
              "normalized_branch_nonadditivity":(laurel_residual(x[:1]+x[1:],u,v,True)
                  -laurel_residual(x[:1],u,v,True)-laurel_residual(x[1:],u,v,True)).abs().max().item()}
    types = ["global" if (i+1)%5==0 else "local" for i in range(35)]
    shared = kv_capacity(types,20,32768,512,1,2,256,2)
    unshared = kv_capacity(types,35,32768,512,1,2,256,2)
    base = torch.arange(2*8*2,dtype=torch.float64).reshape(2,8,2)
    view = base[:,-2:,:]
    copy = view.clone()
    q = tensor([[1,0],[0,1],[1,1],[-1,1],[.5,-.5],[1,-1]])
    keys = tensor([[1,0],[0,1],[1,1],[-1,0],[0,-1],[.5,.5]])
    values = tensor([[0,1],[2,0],[3,1],[1,4],[-1,2],[2,-2]])
    read1,_ = causal_read(q,keys,values,window=2)
    read2,_ = causal_read(-q,keys,values,window=2)
    last_only,_ = causal_read(q[-1:],keys[-2:],values[-2:],torch.tensor([5]),torch.tensor([4,5]),2)
    try:
        causal_read(q,keys[-2:],values[-2:],k_positions=torch.tensor([4,5]),window=2)
    except ValueError:
        prefill_truncated_rejected = True
    else:
        prefill_truncated_rejected = False
    cache = {"condition":"B=1,T=32768,W=512,KV_heads=2,head_dim=256,2 bytes per element; K and V",
             "shared_logical":shared,"unshared_logical":unshared,
             "view_numel_bytes":view.numel()*view.element_size(),"view_storage_bytes":view.untyped_storage().nbytes(),
             "clone_storage_bytes":copy.untyped_storage().nbytes(),
             "shared_kv_different_query_max_difference":(read1-read2).abs().max().item(),
             "last_query_tail_cache_max_error":(read1[-1]-last_only[0]).abs().max().item(),
             "all_prefill_queries_with_only_tail_rejected":prefill_truncated_rejected}
    return {"scope":"Original untrained CPU tensors; algebra and storage observations, not model quality or mobile timing.",
            "ffn":ffn,"ple":ple,"altup":altup,"laurel":laurel,"cache":cache}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="A new JSON file; existing files are refused")
    args=parser.parse_args()
    if args.output.exists():
        parser.error(f"refusing to overwrite: {args.output}")
    result=experiment()
    result["environment"]={"python":platform.python_version(),"torch":torch.__version__,"device":"cpu","dtype":"float64"}
    result["code_sha256"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob("*.py"))}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps({"saved":str(args.output.resolve()),"ffn_error":result["ffn"]["prefix_mask_max_error"],
                      "logical_shared_MiB":result["cache"]["shared_logical"]["MiB"]},ensure_ascii=False))


if __name__ == "__main__":
    main()
