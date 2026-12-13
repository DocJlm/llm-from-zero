"""Isolated HW3 definitions and controls on CPU. Never load third-party checkpoints."""
import ast
from contextlib import redirect_stdout, chdir
from io import StringIO
import math
import os
import platform
from tempfile import TemporaryDirectory

import numpy as np
import torch
from torch import nn
from torch.utils.data import Dataset
from PIL import Image

from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"research/manifests"
SOURCE = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW3_CNN"
NB = SOURCE/"HW3_CNN.ipynb"


def sha(data):
    return sha256(data).hexdigest()


def cells():
    raw = NB.read_bytes()
    assert sha(raw)=="d44d17006f8a0470c70d544982d5ce52bc34ae9722415835f1280a14c71555d0"
    c = json.loads(raw)["cells"]
    assert len(c)==36
    return c


def report(**data):
    target = OUT/(Path(__file__).stem+".json")
    data.update(driver=sha(Path(__file__).read_bytes()),notebook=sha(NB.read_bytes()))
    raw = (json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
    if target.exists():
        assert target.read_bytes()==raw
    else:
        target.write_bytes(raw)
    print(target.name,sha(raw))


class Progress(list):
    def __init__(self,items,**kwargs):
        super().__init__(items)

    def set_description(self,*args):
        pass

    def set_postfix(self,*args):
        pass


class Scalars(dict):
    def add_scalar(self,name,value,step):
        self[name] = value


def code(i):
    return "".join(C[i]["source"])


def reviewed():
    scope = dict(nn=nn,torch=torch,np=np,os=os,math=math,tqdm=Progress,Dataset=Dataset,
                 Image=Image,test_tfm=lambda im:im.size,device="cpu")
    for i,name in [(12,"FoodDataset"),(14,"Classifier"),(17,"trainer")]:
        node, = [n for n in ast.parse(code(i)).body if isinstance(n,(ast.ClassDef,ast.FunctionDef))]
        assert node.name==name
        exec(compile(ast.Module(body=[node],type_ignores=[]),f"cell{i}","exec"),scope)
    config = ast.literal_eval(ast.parse(code(19)).body[1].value)
    assert config["batch_size"]==64 and config["early_stop"]>config["n_epochs"]
    for i in (25,32):
        call = ast.parse(code(i)).body[-1].value
        assert call.func.id=="trainer" and len(call.args)==5 and not call.keywords
    return scope,config


def cnn(scope):
    model = scope["Classifier"]().eval()
    svg = ET.fromstring("".join(C[15]["outputs"][0]["data"]["image/svg+xml"]))
    shapes = {}
    for g in svg.iter():
        if g.get("class")=="node":
            labels = [n.text.strip() for n in g if n.tag.endswith("}text")]
            if len(labels)==2 and labels[0]!="x":
                shapes[labels[0]] = [int(n) for n in labels[1].strip("()").split(",")]
    assert shapes=={k:list(v.shape) for k,v in model.named_parameters()}
    x = torch.randn(1,3,128,128,requires_grad=True)
    z = x
    spatial = []
    for layer in model.cnn:
        z = layer(z)
        if isinstance(layer,nn.MaxPool2d):
            spatial.append(list(z.shape[1:]))
    y = model(x)
    assert y.shape==(1,11) and torch.equal(model.fc(z.flatten(1)),y)
    y.square().sum().backward()
    assert all(t.grad is not None and t.grad.isfinite().all() for t in [x,*model.parameters()])
    return dict(shapes_from_svg=len(shapes),parameters=sum(t.numel() for t in model.parameters()),
                pooled=spatial,output=list(y.shape),input_and_parameter_gradients_finite=True)


def paths(scope):
    # Two spellings of the very same files on Windows.
    assert os.name=="nt"
    root = Path("food11/training")
    root.mkdir(parents=True)
    for name in ("3_2.jpg","5_1.jpg"):
        Image.new("RGB",(8,6)).save(root/name)
    posix = [v.as_posix() for v in sorted(root.iterdir())]
    ctor = scope["FoodDataset"]
    a,b = ctor(str(root)),ctor(str(root),files=posix)
    x = [a[i][1] for i in range(len(a))]
    y = [b[i][1] for i in range(len(b))]
    ref = [int(Path(s).name.split("_")[0]) for s in a.files]
    assert x==[-1,-1] and y==ref==[3,5]
    ignore = nn.CrossEntropyLoss(ignore_index=-1)
    scores = torch.zeros(2,11,requires_grad=True)
    loss = ignore(scores,torch.tensor(x))
    loss.backward()
    assert loss.isnan() and torch.count_nonzero(scores.grad)==0
    return dict(native=x,slash=y,basename=ref,all_ignored_mean="nan",nonzero_score_gradients=0)


def checkpoints(scope,config):
    plain,resnet = (Path(config[name]) for name in ("save_path","resnet_save_path"))
    config = {**config,"n_epochs":1}
    trace = []
    for dims in (11,1000):
        log = Scalars()
        scope["SummaryWriter"] = lambda:log
        model = nn.Linear(2,dims)
        data = [(torch.tensor([[0.,1.],[1.,0.]]),torch.tensor([0,1]))]
        before = model.weight.detach().clone()
        scope["trainer"](data,data,model,config,"cpu")
        assert not plain.exists() and resnet.is_file()
        assert not torch.equal(before,model.weight)
        state = torch.load(resnet,map_location="cpu",weights_only=True)
        assert all(torch.equal(v,state[k]) for k,v in model.state_dict().items())
        assert all(math.isfinite(v) for v in log.values())
        trace.append(dict(weight_shape=list(state["weight"].shape),path=resnet.as_posix()))
    try:
        nn.Linear(2,11).load_state_dict(state)
    except RuntimeError as e:
        assert "size mismatch" in str(e)
    else:
        raise AssertionError("wrong head accepted")
    assert list(Path("models").iterdir())==[resnet]
    return dict(one_step_each=trace,missing=plain.as_posix(),incompatible=True)


def weighting(scope,config):
    log = Scalars()
    scope["SummaryWriter"] = lambda:log
    model = nn.Linear(1,2)
    with torch.no_grad():
        model.weight.zero_()
        model.bias.copy_(torch.tensor([1.,0.]))
    batch = config["batch_size"]
    def example(n,label):
        return torch.zeros(n,1),torch.full((n,),label)
    data = [example(batch,0),example(3430%batch,1)]
    scope["trainer"](data[:1],data,model,dict(config,n_epochs=1,learning_rate=0.),"cpu",True)
    pred = model(torch.cat([x for x,_ in data]))
    labels = torch.cat([y for _,y in data])
    true_loss = nn.CrossEntropyLoss()(pred,labels).item()
    assert log["ACC/valid"]==0.5 and abs(log["Loss/valid"]-true_loss)>.1
    return dict(synthetic_sizes=[len(y) for _,y in data],batch_accuracy=log["ACC/valid"],
                row_accuracy=batch/len(labels),batch_loss=log["Loss/valid"],row_loss=true_loss,
                last_sizes_for_lecture_counts=[n%batch for n in (9866,3430,3347)])


def votes(scope):
    # Two images, two classes, three transformed views and one deterministic view.
    views = torch.tensor([[[4.,0.],[5.,0.]]]*3+[[[0.,3.],[0.,2.]]],dtype=torch.float64)
    for i,name in enumerate(("test_loader_extra1","test_loader_extra2","test_loader_extra3","test_loader")):
        scope[name] = [(x,None) for x in views[i].split(1)]
    scope["model_best"] = nn.Identity()
    # One character differs in a comment. Check the executable statements.
    other = code(33)[code(33).index("test_loaders ="):]
    assert ast.dump(ast.parse(other))==ast.dump(ast.parse(code(29)))
    exec(compile(code(29),"cell29","exec"),scope)
    observed = scope["soft_vote_prediction"].tolist()
    def weighted(values,share):
        return (1-share)*values[:-1].mean(0)+share*values[-1]
    def result(scores):
        return scores.argmax(1).tolist()
    a,b,c = weighted(views,5/8),weighted(views,1/2),weighted(views.softmax(-1),5/8)
    assert observed==result(a)==[1,0] and result(b)==[0,0] and result(c)==[1,1]
    scope["test_loader"] = [(views[0,0:1],None)]
    tail = code(27)[code(27).index("prediction = []"):]
    try:
        exec(compile(tail,"cell27-tail","exec"),scope)
    except TypeError as ex:
        assert "iterable" in str(ex)
    else:
        raise AssertionError("single example unexpectedly worked")
    return dict(view_logits=views.tolist(),cell29=observed,weights=[1/8,1/8,1/8,5/8],weighted_logits=a.tolist(),
                half_logits=result(b),same_weights_on_probabilities=result(c),singleton_cell27="TypeError")


def mixup():
    z = torch.tensor([[1.,0.,-1.],[0.,-2.,3.]],dtype=torch.float64,requires_grad=True)
    left,right = torch.tensor([0,1]),torch.tensor([2,0])
    one_hot = nn.functional.one_hot
    ce = nn.CrossEntropyLoss()
    errors = []
    for k in range(11):
        t = k/10
        target = t*one_hot(left,3).double()+(1-t)*one_hot(right,3).double()
        a = ce(z,target)
        b = t*ce(z,left)+(1-t)*ce(z,right)
        grad = lambda loss: torch.autograd.grad(loss,z)[0]
        errors.append([abs((a-b).item()),(grad(a)-grad(b)).abs().max().item()])
    assert max(map(max,errors))<1e-12
    return dict(cases=len(errors),max_loss_and_gradient_errors=[max(row) for row in zip(*errors)])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    C = cells()
    torch.set_num_threads(1)
    torch.manual_seed(6666)
    scope,config = reviewed()
    with TemporaryDirectory(dir=ROOT/"tmp") as dest, chdir(dest), redirect_stdout(StringIO()):
        dataset = paths(scope)
        saved = checkpoints(scope,config)
        weights = weighting(scope,config)
    report(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,
           cnn=cnn(scope),labels=dataset,checkpoints=saved,validation=weights,
           votes=votes(scope),mixup=mixup(),scope="Synthetic CPU controls only. No Food-11 training or torchvision model.")
