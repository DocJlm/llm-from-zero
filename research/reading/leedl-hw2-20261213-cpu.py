"""Run just the reviewed HW2 frame and classifier definitions on small controls."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
NB = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW2_Classification/HW2_Classification.ipynb"
OUTPUT = ROOT/"research/manifests/leedl-hw2-20261213-cpu.json"


def definitions():
    raw = NB.read_bytes()
    assert sha256(raw).hexdigest()=="aca624b357e92c1576533b47a44d95aac3ce7bc907ea1c6575d378eafda419c9"
    cells = json.loads(raw)["cells"]
    env = dict(torch=torch,nn=nn)
    for index,names in ((8,["shift","concat_feat"]),(15,["BasicBlock","Classifier"])):
        tree = ast.parse("".join(cells[index]["source"]))
        selected = [s for s in tree.body if isinstance(s,(ast.FunctionDef,ast.ClassDef)) and s.name in names]
        assert [s.name for s in selected]==names
        exec(compile(ast.Module(body=selected,type_ignores=[]),f"<hw2 cell {index}>","exec"),env)
    return env


def context(api):
    correct,failures = 0,[]
    for length in (*range(1,14),139,998):
        x = torch.arange(length*39).view(length,39)
        for radius in range(7):
            cols = 2*radius+1
            ref = torch.arange(length)[:,None]+torch.arange(-radius,radius+1)
            expected = x[ref.clamp(0,length-1)].reshape(length,39*cols)
            try:
                actual = api["concat_feat"](x,cols)
            except RuntimeError as problem:
                assert length<radius and "size" in str(problem)
                failures.append([length,cols])
                continue
            assert length>=radius and torch.equal(actual,expected)
            assert torch.equal(actual[:,radius*39:(radius+1)*39],x)
            correct += 1
    assert len(failures)==15 and correct==90
    x = torch.arange(1,7).reshape(6,1)
    witness = api["concat_feat"](x,11)
    return dict(matches=correct,failing_length_width=failures,first=witness[0].tolist(),last=witness[-1].tolist())


def sizes(api):
    sizes = []
    for width in (1,11):
        for repeats,hidden in ((1,256),(6,1024),(2,1700)):
            features = 39*width
            with torch.device("meta"):
                net = api["Classifier"](features,hidden_layers=repeats,hidden_dim=hidden)
            total = sum(p.numel() for p in net.parameters())
            actual = sum(isinstance(layer,nn.Linear) for layer in net.modules())
            assert actual==repeats+2
            assert total==(features+1)*hidden + repeats*(hidden+1)*hidden + (hidden+1)*41
            assert not any(isinstance(layer,nn.Dropout) for layer in net.modules())
            sizes.append(dict(frames=width,repeats=repeats,hidden=hidden,linear_layers=actual,parameters=total))
    torch.manual_seed(0)
    model = api["Classifier"](39).eval()
    with torch.no_grad():
        shape = list(model(torch.zeros(3,39)).shape)
    assert shape==[3,41]
    # Use a small backing allocation to check storage identity before and after slicing.
    x = torch.empty(32,429,dtype=torch.float32)
    y = x[:3]
    assert y.untyped_storage().data_ptr()==x.untyped_storage().data_ptr()
    original_bytes = y.untyped_storage().nbytes()
    del x
    assert y.untyped_storage().nbytes()==original_bytes
    return dict(meta_counts=sizes,cpu_default_shape=shape,logical_bytes=y.numel()*y.element_size(),
                backing_bytes=original_bytes,one_full_feature_buffer_formula_bytes=3000000*39*11*4)


def dropout():
    # Control for zero gradient versus absent gradient, not training on any speech.
    torch.manual_seed(0)
    layer = nn.Dropout(.5)
    observed = layer(torch.ones(3,16))
    assert len(observed.unique(dim=0))==3 and set(observed.flatten().tolist())=={0.,2.}
    parameter = nn.Parameter(torch.ones(2,dtype=torch.float64))
    absent = nn.Parameter(torch.ones(2,dtype=torch.float64))
    opt = torch.optim.AdamW([parameter,absent],lr=.1,weight_decay=.1,foreach=False)
    nn.Dropout(1.)(parameter).sum().backward()
    assert parameter.grad.eq(0).all() and absent.grad is None
    opt.step()
    assert parameter.tolist()==[.99,.99] and absent.tolist()==[1.,1.]
    return dict(control_masks_nonzero=[int(t.count_nonzero()) for t in observed],
                with_zero_grad=parameter.tolist(),with_no_grad=absent.tolist())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    torch.set_num_threads(1)
    api = definitions()
    result = dict(driver=sha256(Path(__file__).read_bytes()).hexdigest(),source=sha256(NB.read_bytes()).hexdigest(),
                  python=sys.version.split()[0],torch=str(torch.__version__),context=context(api),
                  sizes=sizes(api),dropout_control=dropout())
    raw = (json.dumps(result,indent=2)+"\n").encode()
    if OUTPUT.exists():
        assert raw==OUTPUT.read_bytes()
    else:
        with OUTPUT.open("xb") as f:
            f.write(raw)
    print(result["context"],result["sizes"]["meta_counts"],result["dropout_control"])
