"""Run just the fixed router and balance reference cells with four explicit logits on CPU."""
import ast
from fractions import Fraction as Q
from hashlib import sha256
import json
import math
from pathlib import Path

import torch
from torch import nn
import torch.nn.functional as F

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/".references/datawhalechina/llm-algo-leetcode"
ITEMS={
    "02_PyTorch_Algorithms/06_MoE_Router.ipynb":"12b710c33a318116d0959604ebbe1b651c8773c6d935ede57c0405f6f68af97b",
    "02_PyTorch_Algorithms/07_MoE_Load_Balancing_Loss.ipynb":"117afcc84220fced30ea725027880389d552209ab41112081944639d22488136",
    "team_study/part2_l1_202606/group_topic_2.md":"11262a0c1ba8e4dcc385d51f13562ee102651c8580201bbaf4051df3219928ab"
}


def definition(index,cell,name):
    path=list(ITEMS)[index]
    text="".join(json.loads((SOURCE/path).read_bytes())["cells"][cell]["source"])
    node,=[n for n in ast.parse(text).body if getattr(n,"name",None)==name]
    env=dict(torch=torch,nn=nn,F=F)
    exec(compile(ast.Module(body=[node],type_ignores=[]),path,"exec"),env)
    return env[name]


def check():
    for path,expected in ITEMS.items():
        assert sha256((SOURCE/path).read_bytes()).hexdigest()==expected,path
    torch.set_num_threads(1)
    Router=definition(0,12,"TopKRouter")
    balance=definition(1,11,"compute_load_balancing_loss")
    router=Router(4,4,2).double()
    with torch.no_grad():
        router.gate.weight.copy_(torch.eye(4,dtype=torch.float64))
    logits=torch.tensor([math.log(n) for n in (8,4,2,1)],dtype=torch.float64,requires_grad=True)
    weights,indices=router(logits.view(1,1,-1))
    assert indices.tolist()==[[0,1]]
    scores=logits.new_tensor([3,-3])
    direct=(logits[:2].softmax(0)*scores).sum()
    full=logits.softmax(0)
    probability=[Q(x,15) for x in (8,4,2,1)]
    raw_value=Q(4,5)
    full_balance=Q(8,5)
    rows=[
        ("notebook_router",(weights[0]*scores).sum(),1,[Q(4,3),Q(-4,3),0,0]),
        ("softmax_selected_scores",direct,1,[Q(4,3),Q(-4,3),0,0]),
        ("global_without_renormalizing",(full[:2]*scores).sum(),raw_value,
         [p*(x-raw_value) for p,x in zip(probability,(3,-3,0,0))]),
        ("notebook_balance",balance(weights,indices,4,2,1.),2,[0]*4),
        ("balance_with_full_probabilities",2*full[:2].sum(),full_balance,
         [p*(x-full_balance) for p,x in zip(probability,(2,2,0,0))])
    ]
    measurements=[]
    for name,value,expected,grad in rows:
        actual=torch.autograd.grad(value,logits,retain_graph=True)[0].tolist()
        assert abs(value.item()-float(expected))<2e-6
        assert all(abs(a-float(e))<2e-6 for a,e in zip(actual,grad))
        measurements.append(dict(case=name,value=value.item(),gradient=actual,expected=str(expected),
                                 expected_gradient=[str(x) for x in grad]))
    # One expert is always the second choice. It gets many assignments but little weight.
    three=Router(3,3,2).double()
    with torch.no_grad():
        three.gate.weight.copy_(torch.eye(3,dtype=torch.float64))
    pair=torch.tensor([[[1.,9.,.5],[1.,.5,9.]]],dtype=torch.float64).log()
    routing,choices=three(pair)
    asymmetric=balance(routing,choices,3,2,1.).item()
    assert choices.tolist()==[[1,0],[2,0]] and abs(asymmetric-33/40)<2e-6
    counterexample=dict(choices=choices.tolist(),weights=routing.detach().tolist(),loss=asymmetric,
                        fraction=["1/2","1/4","1/4"],mean_weight=["1/10","9/20","9/20"],expected="33/40")
    return dict(revision="518cc451c51a1e86d6e17f304147135d2a8cb379",sources=ITEMS,torch=torch.__version__,
                device=str(logits.device),weights=weights.tolist(),selected=indices.tolist(),rows=measurements,
                below_uniform=counterexample)


if __name__=="__main__":
    assert __debug__
    result=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    for row in result["rows"]:
        print(row["case"],row["value"],row["gradient"])
