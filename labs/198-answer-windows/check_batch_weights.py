"""Compare mean gradients on one actual training batch under unequal CPU partitions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import torch
from torch.nn import functional as F
LAB = Path(__file__).resolve().parent
from cards import PLAN, training_order, training_item, make_cards
from train_cards import CardEncoder, configure


def gradient(model, ids, starts, ends):
    logits_a,logits_b=model(ids)
    loss=(F.cross_entropy(logits_a,starts)+F.cross_entropy(logits_b,ends))/2
    return torch.cat([v.detach().flatten() for v in torch.autograd.grad(loss,model.parameters())])


def stats(candidate, reference):
    error=candidate.double()-reference.double()
    return dict(max_abs=float(error.abs().max()),relative_l2=float(error.norm()/reference.double().norm()))


def measure():
    configure(11)
    model=CardEncoder()
    train,_=make_cards()
    indices=training_order(len(train),0)[:25]
    records=[training_item(train,k,"rotate",0) for k in indices]
    ids,a,b=[torch.tensor(v) for v in list(zip(*records))[:3]]
    full=gradient(model,ids,a,b)
    rows=[]
    for sizes in ([13,12],[7,6,6,6],[5,5,5,5,5]):
        assert sum(sizes)==len(indices)
        gradients=[]
        start=0
        for size in sizes:
            chunk=slice(start,start+size)
            gradients.append(gradient(model,ids[chunk],a[chunk],b[chunk]))
            start+=size
        naive=sum(gradients)/len(sizes)
        # DDP takes the arithmetic mean of ranks. Apply this factor to each local mean first.
        weighted=sum(g*(len(sizes)*n/len(ids)) for g,n in zip(gradients,sizes,strict=True))/len(sizes)
        trial=dict(sizes=sizes,naive=stats(naive,full),weighted=stats(weighted,full))
        assert trial["weighted"]["max_abs"]<1e-5
        if len(set(sizes))>1:
            assert trial["naive"]["max_abs"]>1e-5
        else:
            assert trial["naive"]["max_abs"]<1e-5
        rows.append(trial)
    opt=torch.optim.AdamW(model.parameters(),lr=PLAN["lr"],weight_decay=PLAN["weight_decay"])
    left,right=model(ids);loss=(F.cross_entropy(left,a)+F.cross_entropy(right,b))/2
    loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),PLAN["max_grad_norm"]);opt.step()
    def size(t):return t.numel()*t.element_size()
    memory=dict(parameters=sum(size(p) for p in model.parameters()),gradients=sum(size(p.grad) for p in model.parameters()))
    for key in ("exp_avg","exp_avg_sq","step"):
        memory[key]=sum(size(state[key]) for state in opt.state.values())
    return dict(scope="One CPU process, partitions evaluated sequentially from identical parameters. No DDP process group, GPU, communication timing or peak-memory measurement.",
                model_source_sha256=sha256((LAB/"train_cards.py").read_bytes()).hexdigest(),seed=11,layout="rotate",card_ids=indices,
                total_parameters=full.numel(),partitions=rows,optimizer_states=len(opt.state),tensor_payload_bytes=memory)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Optional new JSON file")
    args=parser.parse_args()
    result=measure()
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False))
