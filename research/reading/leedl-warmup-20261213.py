"""Check the five pinned warm-up files and small tensor examples. Offline, CPU only."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
import platform
import re
import string
import warnings

import fitz
import torch
from torch import nn
from torch.utils.data import DataLoader


root=Path(__file__).resolve().parents[2]
ref=root/".references"
work=ref/"leedl-warmup-20261213"
out=root/"research/manifests"
manifest=json.loads((out/"datawhalechina--leedl-tutorial.json").read_bytes())
names=["Google_Colab_Tutorial","Pytorch_Tutorial_1","Pytorch_Tutorial_2"]
classes=["Colab%20Tutorial%202022.pdf","Pytorch%20Tutorial%201.pdf","Pytorch%20Tutorial%202.pdf"]


def h(b):
    return sha256(b).hexdigest()


def raw(i,ext):
    path="Homework/Warmup/"+names[i]+ext
    item,=[f for f in manifest["files"] if f["path"]==path]
    b=(ref/"datawhalechina/leedl-tutorial"/path).read_bytes()
    assert len(b)==item["bytes"] and h(b)==item["sha256"]
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==item["blob_sha"]
    return b


def stream(cells,i):
    return "".join(o["text"] if isinstance(o["text"],str) else "".join(o["text"])
                   for o in cells[i]["outputs"] if "text" in o)


def src(cell):
    return "".join(cell["source"])


def check_sources():
    calendar=(ref/"leedl-spm-fit-20261210/course.html").read_bytes()
    assert h(calendar)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    pdf=[]
    for i,title in enumerate(names):
        u="https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/"+classes[i]
        data=raw(i,".pdf")
        assert u.encode() in calendar and data==(work/f"slide{i}.pdf").read_bytes()
        doc=fitz.open(stream=data,filetype="pdf")
        assert len(doc)==[21,48,28][i]
        if i==0:
            assert any(x.get("uri")=="https://reurl.cc/Epg3M0" for x in doc[1].get_links())
        if i==1:
            assert ".shape()" in doc[11].get_text()
        pdf.append(dict(fixed=title+".pdf",url=u,sha256=h(data),pages=len(doc),
                        rendered_pages=h("".join(h(x.get_pixmap().samples) for x in doc).encode())))
    original=(work/"colab.ipynb").read_bytes()
    assert h(original)=="3ba45bd414405098bb73b3d34a8d9495381b535b9af446eff969efc01ad30e68"
    fixed,course,pytorch=raw(0,".ipynb"),original,raw(2,".ipynb")
    a,b,c=[json.loads(data)["cells"] for data in [fixed,course,pytorch]]
    assert len(a)==len(b)==23 and len(c)==36
    assert [i for i in range(23) if src(a[i])!=src(b[i])]==[0]
    assert all(left.get("outputs")==right.get("outputs") for left,right in zip(a,b,strict=True))
    assert a[13]["outputs"][0]["ename"]=="MessageError"
    assert "credential propagation was unsuccessful" in "".join(a[13]["outputs"][0]["traceback"])
    assert "No such file or directory: '/content/drive/MyDrive'" in stream(a,16)
    assert stream(a,18).strip()=="/content/ML2022"
    assert all("To: /content/ML2022/pikachu.png" in stream(a,j) for j in (6,20))
    assert all(x.get("execution_count") is None for x in a)
    return dict(fixed_colab=h(fixed),course_colab=h(course),pytorch=h(pytorch),pdf=pdf,
                source_differences=[0],identical_retained_output_cells=[j for j,x in enumerate(a) if x.get("outputs")],
                cells={k:[h(src(x).encode()) for x in v] for k,v in [("fixed",a),("course",b),("pytorch",c)]},
                failed_mount=True,observed_directory=stream(a,18).strip()),c


def nested_values(s):
    return [float(x) for x in re.findall(r"-?\d+\.\d+",s)]


def tensor_checks(c):
    errors={}
    def fails(key,exc,fn):
        try:
            fn()
        except exc as e:
            errors[key]=type(e).__name__
        else:
            raise AssertionError(key)
    # Recover the printed values, not the random generator's original internal state.
    x,y,z=torch.tensor(nested_values(stream(c,3)),dtype=torch.float64).reshape(3,4,5)
    assert x.shape==x.size()==(4,5)
    fails("shape_as_function",TypeError,lambda:x.shape())
    m,idx=torch.max(x,0)
    assert idx.tolist()==[2,1,1,3,3] and x.max().item()==1.7094
    for i in (5,6,7,8,9):
        printed="".join(c[i]["outputs"][0]["text"])
        assert m.tolist()==nested_values(printed)
        assert re.findall(r"\d+",printed.split("tensor(")[-1])==[str(v) for v in idx.tolist()]
    assert torch.maximum(x,y).flatten().tolist()==nested_values(stream(c,12))
    assert torch.equal(torch.max(x,y),torch.maximum(x,y))
    assert torch.equal(torch.max(input=x,dim=0)[0],m)
    assert torch.equal(torch.max(x,0,False)[1],idx)
    kept=torch.max(x,dim=0,keepdim=True)
    assert kept[0].shape==kept[1].shape==(1,5)
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        torch.max(x,0,False,out=kept)
    assert kept[0].shape==kept[1].shape==(5,)
    right=(torch.empty_like(m),torch.empty_like(idx))
    with warnings.catch_warnings(record=True) as good:
        warnings.simplefilter("always")
        torch.max(x,0,False,out=right)
    assert not good and torch.equal(right[0],m) and torch.equal(right[1],idx)
    fails("positional_out",TypeError,lambda:torch.max(x,0,False,right))
    fails("bool_dim",TypeError,lambda:torch.max(x,True))
    fails("add_transposed",RuntimeError,lambda:x+y.T)
    assert (x+y.T.transpose(0,1)).shape==(4,5)
    cls=torch.tensor([1.,2.,3.,4.,0.])
    logits=torch.arange(25,dtype=torch.float64).reshape(5,5)/3
    ce=nn.CrossEntropyLoss()
    fails("float_class_index",RuntimeError,lambda:ce(logits,cls))
    soft=nn.functional.one_hot(cls.long(),5).to(logits)
    left,right=ce(logits,cls.long()),ce(logits,soft)
    assert torch.allclose(left,right,rtol=0,atol=1e-14)
    assert all(c[i]["outputs"][0]["ename"]==name for i,name in
               [(10,"TypeError"),(11,"TypeError"),(16,"RuntimeError"),(18,"RuntimeError"),
                (20,"RuntimeError"),(22,"RuntimeError")])
    assert "2048,3,244,244" in src(c[20]) and "512 images" in src(c[20])
    assert "out of memory" in "".join(c[20]["outputs"][0]["traceback"])
    letters=[]
    for i,alphabet in [(29,string.ascii_lowercase),(33,string.ascii_lowercase),(35,string.ascii_letters)]:
        printed=re.findall(r"[a-zA-Z]",stream(c,i))
        assert Counter(printed)==Counter(alphabet)
        gen=torch.Generator().manual_seed(123)
        groups=list(DataLoader(alphabet,batch_size=5,shuffle=i!=29,generator=gen))
        assert Counter(v for g in groups for v in g)==Counter(alphabet)
        letters.append(dict(cell=i,items=len(printed),cpu_batch_sizes=[len(g) for g in groups]))
    return dict(axis0_max=m.tolist(),indices=idx.tolist(),errors=errors,shape_warning=[str(w.message)[:124] for w in seen],
                matched_out_warning_count=len(good),index_ce=left.item(),one_hot_ce=right.item(),alphabet=letters,
                input_bytes_only={n:n*3*244*244*4 for n in (512,2048)})


def per_example():
    # Saved weights and evaluation mode answer different questions from gradient recording.
    u=torch.tensor([[1.,0.],[-1.,1.]],requires_grad=True)
    u.square().sum().backward()
    assert torch.equal(u.grad,2*u)
    inputs=[torch.zeros(2,w,3) for w in [1,3,2]]
    assert list(torch.cat(inputs,1).shape)==[2,6,3]
    layer=nn.Linear(32,64)
    assert layer.weight.shape==(64,32) and layer(torch.ones(10,5,32)).shape==(10,5,64)
    layer.eval()
    assert layer(torch.ones(1,32)).requires_grad
    with torch.no_grad():
        assert not layer(torch.ones(1,32)).requires_grad
    # The last batch has one row. Preserve its batch dimension for a scalar target.
    pred=torch.tensor([0.,0.,0.,0.,2.])
    parts=pred.split(4)
    losses=[v.square().mean().item() for v in parts]
    weighted=sum(len(v)*m for v,m in zip(parts,losses))/len(pred)
    assert weighted==0.8 and sum(losses)/2==2
    return dict(gradient=u.grad.tolist(),weighted=weighted,batch_mean=sum(losses)/2,
                eval_with_grad=True,eval_no_grad=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    torch.manual_seed(987)
    assert manifest["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    evidence,pt=check_sources()
    report=dict(commit=manifest["commit"],python=platform.python_version(),torch=torch.__version__,pymupdf=fitz.VersionBind,
                driver=h(Path(__file__).read_bytes()),sources=evidence,tensors=tensor_checks(pt),slides=per_example(),
                scope="Offline CPU checks on printed inputs and tiny examples. No GPU allocation, mounting or Colab execution.")
    (out/(Path(__file__).stem+".json")).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",
                                                  encoding="utf8",newline="\n")
    print(report["tensors"])
