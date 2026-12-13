"""CPU controls for the reviewed attribution definitions, without opening upstream weights."""
import ast
import platform
from types import SimpleNamespace

import numpy as np
import tokenizers
from tokenizers import BertWordPieceTokenizer
import torch
from torch import nn
from torch.optim import Adam
from torch.autograd import Variable

from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"research/manifests"
SOURCE = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW9_ExplainableAI"
NB = SOURCE/"HW09-ExplainableAI.ipynb"


def sha(data):
    return sha256(data).hexdigest()


def cells():
    raw = NB.read_bytes()
    assert sha(raw)=="701db96a06d6641debc440106cee92703b6d801ead5c5af210ec5e26ed6ff950"
    c = json.loads(raw)["cells"]
    assert len(c)==62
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


def take(i,scope):
    # No installs, downloaded models, notebook examples, or data-loading statements.
    items = [n for n in ast.parse("".join(C[i]["source"])).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
    assert [n.name for n in items]=={
        11:["Classifier"],21:["normalize","compute_saliency_maps"],24:["normalize","smooth_grad"],
        26:["normalize","filter_explanation"],31:["IntegratedGradients","normalize"],
        57:["euclidean_distance","cosine_similarity","get_select_embedding"]}[i]
    tree = ast.Module(body=items,type_ignores=[])
    changes = 0
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="cuda":
            assert not node.args and not node.keywords
            node.func.attr = "cpu"
            changes+=1
    exec(compile(tree,f"cell{i}","exec"),scope)
    return changes


class Polynomial(nn.Module):
    def __init__(self,power):
        super().__init__()
        self.power = power

    def forward(self,x):
        rows = x.flatten(1)
        f = 3*rows[:,0]**self.power-2*rows[:,1]+5*rows[:,2]+7
        return torch.stack((f,torch.zeros_like(f)),1)


def integrate(scope):
    values = torch.tensor([2.,3.,0.],dtype=torch.float64).reshape(1,1,1,3)
    records = []
    for power in (1,2):
        model = Polynomial(power)
        ig = scope["IntegratedGradients"](model)
        gap = (model(values)-model(torch.zeros_like(values)))[0,0].item()
        for steps in (1,2,10,100):
            avg = ig.generate_integrated_gradients(values.clone(),0,steps).reshape(-1)
            expected = np.array([3 if power==1 else 6*(steps-1)/steps,-2,5])
            assert np.allclose(avg,expected,rtol=0,atol=1e-12)
            fixed = avg*values.reshape(-1).numpy()
            error = abs(fixed.sum()-gap)
            assert abs(error-(0 if power==1 else 12/steps))<1e-12
            records.append(dict(power=power,steps=steps,score_change=gap,returned=avg.tolist(),
                                returned_sum=float(avg.sum()),times_delta=fixed.tolist(),absolute_residual=float(error)))
    return records


class TwoScores(nn.Module):
    def forward(self,x):
        z = x.flatten(1)
        return torch.stack((2*z[:,0],4*z[:,1]),1)


def explain(scope):
    # Fresh tensors per call because the CUDA-to-CPU adaptation can otherwise alias the input.
    x = torch.zeros(1,1,1,3,requires_grad=True)
    scores = TwoScores()(x)
    g, = torch.autograd.grad(scores[0,0],x)
    u = scope["compute_saliency_maps"](x.detach().clone(),torch.tensor([0]),TwoScores())
    assert torch.equal(g.flatten(),torch.tensor([2.,0.,0.]))
    assert torch.equal(u.flatten(),torch.tensor([.5,1.,0.]))
    assert torch.isnan(scope["normalize"](torch.ones(3))).all()
    return dict(target_score_gradient=g.flatten().tolist(),normalized_loss_map=u.flatten().tolist(),
                constant_map="all NaN")


class Capture(nn.Module):
    def __init__(self):
        super().__init__()
        self.seen = []

    def forward(self,x):
        self.seen.append(x.detach().clone())
        return TwoScores()(x)


def noise(scope):
    observed = []
    for width in (1.,.5,2.):
        base = torch.tensor([0.,.5,1.]).view(1,1,3)*width
        model = Capture()
        torch.manual_seed(2023)
        out = scope["smooth_grad"](base,torch.tensor(0),model,500,.4)
        samples = (torch.cat(model.seen)-base).flatten()
        std = (.4/width)**2
        torch.manual_seed(2023)
        exact = torch.stack([base+torch.empty_like(base).normal_(0,std) for _ in range(500)])
        assert torch.equal(torch.cat(model.seen),exact) and np.isfinite(out).all()
        observed.append(dict(range=width,std_argument=std,n=samples.numel(),sample_std=samples.std().item()))
    try:
        scope["smooth_grad"](torch.ones(1,1,3),torch.tensor(0),Capture(),1,.4)
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("constant input not rejected")
    return dict(runs=observed,constant="ZeroDivisionError")


class Probe(nn.Module):
    def __init__(self):
        super().__init__()
        self.cnn = nn.Sequential(nn.Conv2d(1,1,1,bias=False))
        nn.init.ones_(self.cnn[0].weight)

    def forward(self,x):
        return self.cnn(x)


def filters(scope):
    with torch.device("meta"):
        cnn = scope["Classifier"]()
        shape = list(cnn(torch.empty(1,3,128,128)).shape)
    selected = {str(i):str(cnn.cnn[i]) for i in (6,23)}
    assert shape==[1,11] and all(isinstance(cnn.cnn[i],nn.Conv2d) for i in (6,23))
    assert sum(isinstance(m,nn.Conv2d) for m in cnn.cnn)==11
    model = Probe()
    x = torch.tensor([[0.,.2],[.4,1.]]).reshape(1,1,2,2)
    before = x.clone()
    original,final = scope["filter_explanation"](x.clone(),model,0,0,iteration=2,lr=.1)
    assert torch.equal(original,before[:,0]) and torch.allclose(final,before.squeeze()+.2)
    assert not model.cnn[0]._forward_hooks
    return dict(meta_output=shape,selected=selected,before=original.tolist(),after=final.tolist(),
                successful_call_removed_hook=True)


def chinese(scope):
    vocab = ROOT/".references/leedl-classification-20261213/bert-zh-vocab.txt"
    raw = vocab.read_bytes()
    assert sha(raw)=="45bbac6b341c319adc98a532532882e91a9cefc0329aa57bac9ae761c27b291c"
    tokenizer = BertWordPieceTokenizer(str(vocab))
    sentences = [ast.literal_eval(v.value)[0] for v in ast.parse("".join(C[54]["source"])).body[1:]]
    indices = ast.literal_eval(ast.parse("".join(C[56]["source"])).body[0].value)
    assert len(sentences)==len(indices)==10
    positions = []
    for i,(text,index) in enumerate(zip(sentences,indices)):
        assert text[index:index+2]=="蘋果"
        enc = tokenizer.encode(text)
        states = torch.arange(13*len(enc.ids)).reshape(13,1,len(enc.ids),1)
        # Adapt the low-level tokenizer's (start, end) index to the expected TokenSpan attributes.
        tokens = SimpleNamespace(word_to_tokens=lambda j:SimpleNamespace(start=enc.word_to_tokens(j)[0]))
        out = SimpleNamespace(hidden_states=states)
        for j in (index,index+1):
            start,end = enc.word_to_tokens(j)
            assert end==start+1 and enc.tokens[start]==text[j] and enc.offsets[start]==(j,j+1)
            v = scope["get_select_embedding"](out,tokens,j)
            assert v.item()==12*len(enc.ids)+start
            positions.append([i,j,start,enc.ids[start]])
    a,b = np.array([3.,4.]),np.array([6.,8.])
    cosine,distance = scope["cosine_similarity"],scope["euclidean_distance"]
    assert cosine(a,b)==1 and distance(a,b)==5
    return dict(vocab_sha256=sha(raw),revision="8f23c25b06e129b6c986331a13d8d025a92cf0ea",
                sentence_character_token_id=positions,synthetic_layer=12,cosine=float(cosine(a,b)),distance=float(distance(a,b)))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    C = cells()
    torch.set_num_threads(1)
    scope = dict(nn=nn,torch=torch,np=np,Adam=Adam,Variable=Variable,tqdm=lambda items,**kw:items)
    edits = {str(i):take(i,scope) for i in (11,21,24,26,31,57)}
    report(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,tokenizers=tokenizers.__version__,
           cuda_to_cpu=edits,ig=integrate(scope),loss=explain(scope),noise=noise(scope),
           filters=filters(scope),chinese=chinese(scope),
           scope="CPU controls, meta shapes and vocabulary only. No upstream weights, original hidden states or Gradescope.")
