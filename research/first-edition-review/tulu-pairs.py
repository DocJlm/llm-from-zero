"""Score the reader's Lab55 policy with the release's actual sum/length DPO functions."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from typing import Tuple

import torch
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def run(book):
    folder=book/"labs/55-dpo"
    sys.path.insert(0,str(folder))
    import dpo
    torch.set_num_threads(1)
    f=dpo.read_fixture()
    saved=folder/"outputs/cpu-formal-identity-v2"
    report=json.loads((saved/"report.json").read_bytes())
    step=saved/"step0.pt"
    assert sha256(step.read_bytes()).hexdigest()==report["restoration"]["disk"]["files"]["step0.pt"]
    data=torch.load(step,map_location="cpu",weights_only=True)
    # This is a forward/gradient comparison on saved weights, not a resumed optimizer run.
    policy,ref=dpo.build_initial(f)
    policy.load_state_dict(data["policy"])
    ref.load_state_dict(data["reference"])
    assert dpo.state_hash(ref)==data["reference_hash"] and data["step"]==0
    ids,labels=dpo.batch(f)
    path=ROOT/".references/tulu3-ifeval/open-instruct/open_instruct/dpo_utils.py"
    names={"_get_batch_logps","dpo_loss"}
    nodes=[n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==names
    env=dict(torch=torch,Tuple=Tuple,F=F)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),"exec"),env)
    results=[]
    for beta in [f["loss"]["beta"],5]:
        for mode in ["sum","mean"]:
            native=dpo.evaluate(policy,ref,ids,labels,beta,mode)
            local_grads=torch.autograd.grad(native[0],list(policy.parameters()))
            logits=policy(ids)
            with torch.no_grad():
                reference=ref(ids)
            get=env["_get_batch_logps"]
            a=get(logits,labels,mode=="mean")
            b=get(reference,labels,mode=="mean")
            ac,ar=a.chunk(2)
            bc,br=b.chunk(2)
            losses,_,_=env["dpo_loss"](ac,ar,bc,br,beta)
            avg=losses.mean()
            upstream_grads=torch.autograd.grad(avg,list(policy.parameters()))
            err=max((u-v).abs().max().item() for u,v in zip(upstream_grads,local_grads,strict=True))
            max_score=max((a-native[2]).abs().max().item(),(b-native[3]).abs().max().item())
            assert max_score<1e-12 and (losses-native[5]["pair_losses"]).abs().max().item()<1e-12 and err<1e-12
            if beta==f["loss"]["beta"]:
                key={"sum":"before","mean":"length_mean_alternative"}[mode]
                assert abs(report[key]["loss"]-avg.item())<1e-12
            results.append(dict(reduction=mode,beta=beta,loss=avg.item(),margins=native[5]["margins"].detach().tolist(),
                                saved_counts=native[4].tolist(),parameters=sum(g.numel() for g in upstream_grads),
                                max_gradient_error=err,max_score_error=max_score))
    assert all(row["parameters"]==840 for row in results)
    return dict(step0=sha256(step.read_bytes()).hexdigest(),upstream=sha256(path.read_bytes()).hexdigest(),
                python=platform.python_version(),torch=str(torch.__version__),rows=results,
                scope="Saved CPU policy/reference tensors and original Tulu DPO helpers. No optimizer update or Tulu weights.")


if __name__=="__main__":
    assert __debug__
    book=Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)>1 else ROOT
    print(json.dumps(run(book),indent=2))
