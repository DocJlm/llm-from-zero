"""Replay selected definitions from the hash-locked course handouts on small CPU tensors."""
import ast
import argparse
import json
import math
from hashlib import sha256
from pathlib import Path
import warnings

import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.utils import prune

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT/".references/leedl-public-notebooks-20261211"
LOCAL = ROOT/".references/datawhalechina/leedl-tutorial/Homework"
FILES = {
    "compression":(PUBLIC/"1S7J12rzL4m5BjSk0QqYw2cnrcqP46VuV.ipynb","804b423b7ce85bebedc2c74ab93c483e82307f7fc091c394867846125afa0f5b"),
    "pruning":(PUBLIC/"1Wy4EemeVnP7xUD8bMn-725j0qeJ3AplB.ipynb","1a7b5032e2987c6bd3ec6c68733f718a781b5af5a1059134b0229b36d502fcfd"),
    "continual":(PUBLIC/"11XAhRjXoiQhGfs0LMw6qD2eqPVsPQUxn.ipynb","3ed9cac5152748b788c5cb89626fcbaf0ec44a5a725ff59ef2f43eea0ae8b046"),
    "local13":(LOCAL/"HW13_NetworkCompress/HW13-networkCompress.ipynb","4a827af72fcce21839f282276981047ca1c6eabfca840a5c3d801e3edaca2a0d"),
    "local14":(LOCAL/"HW14_LifeLongML/HW14-LifeLongMachineLearning.ipynb","45b5678cbc7fe9c38b3cc0692e1a0dd625946759a34c850bdb3d72759432d4e6"),
}


def definitions(books, book, index, name):
    node, = [n for n in ast.parse("".join(books[book][index]["source"])).body
             if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name]
    space = dict(torch=torch,nn=nn,F=F)
    exec(compile(ast.Module(body=[node],type_ignores=[]),name,"exec"),space)
    return space[name]


def compression(books):
    model = definitions(books,"compression",19,"StudentNet")().eval()
    assert sum(p.numel() for p in model.parameters())==87907
    assert model(torch.zeros(1,3,224,224)).shape==(1,11)
    sep=definitions(books,"compression",16,"dwpw_conv")(2,4,3)
    weights=[layer.weight.numel() for layer in sep]
    biases=[layer.bias.numel() for layer in sep]
    assert weights==[18,8] and biases==[2,4]
    task = definitions(books,"compression",24,"loss_fn_kd")
    local = definitions(books,"local13",28,"loss_fn_kd")
    teacher=torch.tensor([[math.log(3),0.]],dtype=torch.float64)
    label=torch.tensor([0])
    assert task(teacher,label,teacher) is None
    trials=[]
    for odds in (3,9):
        student=torch.tensor([[math.log(odds),0.]],dtype=torch.float64,requires_grad=True)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="reduction: 'mean'.*")
            observed=local(student,label,teacher,alpha=1.,temperature=1.)
        correct=F.kl_div(student.log_softmax(-1),teacher.softmax(-1),reduction="batchmean")
        p=student.softmax(-1).detach()
        q=teacher.softmax(-1)
        oracle=(q*(q.log()-p.log())).sum()
        torch.testing.assert_close(correct,oracle)
        observed_grad,=torch.autograd.grad(observed,student)
        grad,=torch.autograd.grad(correct,student)
        torch.testing.assert_close(grad,p-q)
        trials.append(dict(student_odds=odds,local_loss=observed.item(),local_gradient=observed_grad.tolist()[0],
                           kl_teacher_student=correct.item(),kl_gradient=grad.tolist()[0]))
    assert trials[0]["local_loss"]==0 and abs(trials[0]["local_gradient"][0])>.01
    assert trials[1]["local_loss"]<0<trials[1]["kl_teacher_student"]
    return dict(student_parameters=87907,output_shape=[1,11],depthwise_pointwise_weights=weights,
                depthwise_pointwise_biases=biases,public_kd_returns_none=True,trials=trials)


def masks(books):
    model=definitions(books,"pruning",1,"LeNet")()
    names={name for name,_ in model.named_parameters()}
    raw=sum(p.numel() for p in model.parameters())
    space=dict(model=model,torch=torch,prune=prune)
    exec(compile("".join(books["pruning"][3]["source"]),"public-pruning-cell-3","exec"),space)
    values={n:dict(positions=m.weight_mask.numel(),zeros=(m.weight_mask==0).sum().item())
            for n,m in model.named_modules() if hasattr(m,"weight_mask")}
    assert values=={"conv1":{"positions":54,"zeros":11},"conv2":{"positions":864,"zeros":173}}
    assert {n for n,_ in model.named_parameters()}==(names-{"conv1.weight","conv2.weight"})|{"conv1.weight_orig","conv2.weight_orig"}
    assert sum(p.numel() for p in model.parameters())==raw and model(torch.ones(1,1,28,28)).shape==(1,10)
    return dict(per_layer=values,unchanged_parameter_elements=raw,additional_mask_elements=918)


def guards(books):
    model=nn.Linear(1,2,bias=False,dtype=torch.float64)
    with torch.no_grad():
        model.weight.zero_()
    x=torch.ones(2,1,dtype=torch.float64)
    y=torch.tensor([0,1])
    single=[(x[:1],y[:1])]
    split=single+[(x[1:],y[1:])]
    starter_ewc=definitions(books,"continual",29,"ewc")
    empty=starter_ewc(model,None,"cpu",[])
    assert torch.count_nonzero(empty._precision_matrices["weight"])==0
    try:
        starter_ewc(model,single,"cpu",[])
    except AttributeError as exc:
        error=str(exc)
        assert error=="'ewc' object has no attribute 'model'"
    else:
        raise AssertionError("Expected the original nonempty-data branch to fail.")
    stored=books["continual"][30]["outputs"]
    assert any(o.get("output_type")=="error" and error in "".join(o["traceback"]) for o in stored)
    first=definitions(books,"local14",21,"ewc")
    def values(cls, batches, prev):
        return cls(model,batches,"cpu",prev)._precision_matrices["weight"]
    paired=values(first,[(x,y)],[]).flatten().tolist()
    separate=values(first,split,[]).flatten().tolist()
    assert paired==[0.,0.] and separate==[.25,.25]
    history=[]
    cumulative=first(model,None,"cpu",history)
    increments=[]
    for _ in range(4):
        history.append(cumulative._precision_matrices)
        cumulative=first(model,single,"cpu",history)
        increments.append(cumulative._precision_matrices["weight"][0].item())
    assert increments==[.25,.5,1.,2.]
    with torch.no_grad():
        model.weight.copy_(torch.tensor([[1.],[0.]],dtype=torch.float64))
    starter=values(definitions(books,"continual",32,"mas"),single,[]).flatten().tolist()
    local=values(definitions(books,"local14",24,"mas"),single,[]).flatten().tolist()
    assert starter==[0.,0.] and local==[2.,0.]
    return dict(public_ewc_nonempty_error=error,local_ewc_one_batch=paired,local_ewc_two_batches=separate,local_ewc_accumulated_history=increments,
                independent_increment_sum=[.25,.5,.75,1.],mas_starter=starter,mas_local=local)


def projections(books):
    cls=definitions(books,"continual",41,"scp")
    directions=torch.tensor([[1.,0.],[-1.,0.]])
    def selected(npoints,ndim):
        assert (npoints,ndim)==(2,2)
        return directions.T
    # Supply fixed directions at the original sampler boundary, keeping the class body intact.
    cls.calculate_importance.__globals__["sample_spherical"]=selected
    model=nn.Linear(1,2,bias=False)
    x=torch.ones(1,1)
    run=cls(model,[(x,torch.tensor([0]))],2,"cpu",[])
    accumulated=run._precision_matrices["weight"].flatten()
    gradients=[torch.autograd.grad(model(x).mean(0)@v,model.weight)[0] for v in directions]
    diagonal=torch.stack(gradients).square().mean(0).flatten()
    assert accumulated.tolist()==[0.,0.] and diagonal.tolist()==[1.,0.]
    return dict(directions=directions.tolist(),square_of_projection_average=accumulated.tolist(),
                mean_squared_projection_gradient=diagonal.tolist())


def fetch_public():
    from urllib.request import urlopen
    manifest=json.loads((ROOT/"research/manifests/leedl-hw13-14-public-20261211.json").read_bytes())
    PUBLIC.mkdir(parents=True,exist_ok=True)
    for row in manifest["public"]:
        target=PUBLIC/(row["id"]+".ipynb")
        if target.exists():
            assert sha256(target.read_bytes()).hexdigest()==row["sha256"],target
            continue
        with urlopen(row["export_url"],timeout=35) as response:
            raw=response.read(row["bytes"]+1)
        assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"],target
        with target.open("xb") as out:
            out.write(raw)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-public",action="store_true",help="Fetch any missing public Notebook, requiring the recorded bytes.")
    if parser.parse_args().fetch_public:
        fetch_public()
    torch.set_num_threads(1)
    torch.manual_seed(42)
    books={}
    for name,(p,expected) in FILES.items():
        raw=p.read_bytes()
        assert sha256(raw).hexdigest()==expected,p
        books[name]=json.loads(raw)["cells"]
    result=dict(inputs={n:dict(sha256=h,cells=len(books[n])) for n,(p,h) in FILES.items()},
                torch=torch.__version__,device="cpu",compression=compression(books),pruning=masks(books),
                continual=guards(books),scp=projections(books))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(result["compression"],result["pruning"],result["continual"])
