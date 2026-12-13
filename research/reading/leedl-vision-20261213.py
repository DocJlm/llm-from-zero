"""Read preserved sources and archive metadata. No notebook execution, generated media or submissions."""
import ast
from base64 import b64decode
from collections import Counter
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import re
from struct import unpack_from
from zipfile import ZipFile

import fitz
from PIL import Image
import torch


root=Path(__file__).resolve().parents[2]
ref=root/".references"
work=ref/"leedl-vision-20261213"
out=root/"research/manifests"
source=json.loads((out/"datawhalechina--leedl-tutorial.json").read_bytes())
links={6:"10lHBPFoNhTiiPe-yZ7SwAV1wwrkGc4En",10:"1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO"}


def h(raw):
    return sha256(raw).hexdigest()


def fixed(n,ext):
    entry,=[e for e in source["files"] if e["path"].startswith(f"Homework/HW{n}_") and e["path"].endswith(ext)]
    raw=(ref/"datawhalechina/leedl-tutorial"/entry["path"]).read_bytes()
    assert h(raw)==entry["sha256"] and sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==entry["blob_sha"]
    return raw


def files(n):
    a=fixed(n,".pdf")
    b=(work/f"hw{n}.pdf").read_bytes()
    if n==6:
        assert a==b
    else:
        assert h(b)=="ed44f3b3b8a1b929cc300e0b4226873b15c645fdefb2f3c735049f82923a95aa"
    x,y=[fitz.open(stream=p,filetype="pdf") for p in [a,b]]
    assert len(x)==len(y)=={6:26,10:31}[n]
    for doc in (x,y):
        assert any(links[n] in link.get("uri","") for page in doc for link in page.get_links())
    text,images=[],[]
    for i,(p,q) in enumerate(zip(x,y,strict=True),1):
        if p.get_text()!=q.get_text():
            text.append(i)
        if p.get_pixmap().samples!=q.get_pixmap().samples:
            images.append(i)
    assert (text,images)==(([],[]) if n==6 else ([7],[7,10]))
    return dict(pages=len(x),fixed=h(a),course=h(b),text_changed=text,render_changed=images)


def book(b):
    cells=json.loads(b)["cells"]
    png=[]
    for i,c in enumerate(cells):
        for j,o in enumerate(c.get("outputs",[])):
            if "image/png" in o.get("data",{}):
                data=b64decode("".join(o["data"]["image/png"]))
                png.append(dict(cell=i,output=j,sha256=h(data),shape=list(Image.open(BytesIO(data)).size)))
    return dict(sha256=h(b),kinds=Counter(x["cell_type"] for x in cells),
                blank=[i for i,x in enumerate(cells) if not "".join(x["source"]).strip()],
                cells=[h("".join(x["source"]).encode()) for x in cells],pictures=png),cells


def syntax(c,normalize=False):
    t=ast.parse("".join(c["source"]))
    for node in ast.walk(t):
        if hasattr(node,"body") and isinstance(node.body,list):
            node.body=[v for v in node.body if not (isinstance(v,ast.Expr) and isinstance(v.value,ast.Constant)
                                                     and isinstance(v.value.value,str))]
    if normalize:
        call,=[n for n in ast.walk(t) if isinstance(n,ast.Call) and ast.unparse(n.func)=="super"]
        assert ast.unparse(call)=="super(Generator, self)"
        call.args.clear()
    return ast.dump(t)


def compare(c,e):
    checks=[]
    for i,j in [(9,8),(12,10),(14,13),(15,14),(16,15),(18,17),(22,22)]:
        a,b=syntax(c[i],normalize=i==14),syntax(e[j])
        assert a==b
        checks.append([i,j,h(a.encode())])
    configs=[]
    for d in (c,e):
        cfg=ast.parse("".join(d[20]["source"])).body[0].value
        values={k.value:v.value for k,v in zip(cfg.keys,cfg.values,strict=True) if isinstance(v,ast.Constant)}
        configs.append(values)
    assert [q["n_epoch"] for q in configs]==[5,1]
    assert all(q["z_dim"]==100 and q["batch_size"]==64 for q in configs)
    return dict(ast_pairs=checks,configs=configs,scope="Standalone strings omitted. Generator super arguments normalized.")


def directory():
    # Two exact HTTP ranges of the public file. Never read compressed image payloads.
    trailer=(work/"tail.bin").read_bytes()
    data=(work/"directory.bin").read_bytes()
    assert h(trailer)=="d457f4f42195bc30ad2afb7c2c6b4b1a2c42a9e85e6cec38b6d5293dd3531d03"
    assert h(data)=="ee291560db8809d6b082e0e313244004eba5d0d0d55bc755005bb52bb1eb95c6"
    assert len(trailer)==512
    end=trailer.rindex(b"PK\x06\x06")
    count,size,start=unpack_from("<QQQ",trailer,end+32)
    assert count==71315 and size==len(data) and start==446018555
    assert start+size==452069309-len(trailer)+end
    assert data[-end:]==trailer[:end]
    names=set()
    i=0
    while i<len(data):
        assert data[i:i+4]==b"PK\x01\x02"
        n,a,b=unpack_from("<HHH",data,i+28)
        key=data[i+46:i+46+n].decode()
        assert key not in names
        names.add(key)
        i+=46+n+a+b
    assert i==len(data) and len(names)==count
    assert names=={"faces/"}|{f"faces/{j}.jpg" for j in range(71314)}
    full,last=divmod(len(names)-1,64)
    return dict(dataset_revision="81e35ae03e23e02427bb4ce8f2089af2049dd00a",
                ranges=[[start,start+size-1,h(data)],[452068797,452069308,h(trailer)]],
                total_read=len(data)+len(trailer),unique_bytes=size+len(trailer)-end,
                members=count,jpeg_names=count-1,batches_64=[full,last],images_checked=0)


def data10(cells):
    b=(work/"hw10-0.zip").read_bytes()
    assert b==(work/"hw10-1.zip").read_bytes() and h(b)=="908332792cadd14b87112f823c94855c04c8c92e5c55c831d54abd4f4c918e89"
    labels="airplane automobile bird cat deer dog frog horse ship truck".split()
    names={f"{k}/{k}{j}.png" for k in labels for j in range(1,21)}
    with ZipFile(BytesIO(b)) as z:
        assert len(z.infolist())==len(set(z.namelist()))==211
        assert set(z.namelist())=={"data/"}|{"data/"+k+"/" for k in labels}|{"data/"+k for k in names}
        for item in z.infolist():
            d=z.read(item)
            if not item.is_dir():
                with Image.open(BytesIO(d)) as im:
                    assert im.format=="PNG" and im.size==(32,32) and im.mode=="RGB"
                    im.verify()
    log="".join(cells[22]["outputs"][0]["text"])
    for marker in ["fgsm","ifgsm"]:
        part=log.split("/kaggle/working/"+marker+"\n")[1].split("/kaggle/working")[0]
        assert Counter(t for t in part.splitlines() if t.endswith(".png"))==Counter(names)
    return dict(sha256=h(b),bytes=len(b),png=len(names),label_directories=len(labels),
                source_member_check=True,retained_name_lists=2,recorded_output_bytes_checked=False)


def scalar_checks():
    # Fixed analytic examples for distinguishing covariance, normalization and layer gradients.
    x=torch.tensor([[1.,1.],[-1.,-1.]],dtype=torch.float64)
    y=x*torch.tensor([1.,-1.])
    assert torch.equal(x.mean(0),y.mean(0)) and torch.equal(x.std(0),y.std(0))
    a,b=x.T@x/2,y.T@y/2
    assert torch.count_nonzero(a@b)==0
    distance=float((a+b).trace())
    assert distance==4
    samples=torch.tensor([1.,2.,4.],dtype=torch.float64,requires_grad=True)
    norm=torch.nn.BatchNorm1d(1,affine=False,dtype=torch.float64)
    jac=torch.autograd.functional.jacobian(lambda t:norm(t[:,None]).flatten(),samples)
    assert jac[0,1].abs()>0.01 and jac.sum(1).abs().max()<1e-12
    assert torch.autograd.grad(norm(samples[:,None]).sum(),samples)[0].abs().max()<1e-12
    w=torch.tensor([1.,2.,3.,4.],dtype=torch.float64,requires_grad=True)
    v=torch.tensor(2.,dtype=torch.float64,requires_grad=True)
    dx,dw=torch.autograd.grad(w.prod()*v,(v,w))
    assert dx.item()==24 and dw.tolist()==[48.,24.,16.,12.]
    return dict(covariances=[a.tolist(),b.tolist()],squared_gaussian_distance=distance,
                batchnorm_jacobian=jac.tolist(),input_gradient=dx.item(),parameter_gradients=dw.tolist())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    assert source["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    calendar=(ref/"leedl-spm-fit-20261210/course.html").read_bytes()
    assert h(calendar)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    assert all(k.encode() in calendar for k in links.values())
    f,c=book(fixed(6,".ipynb"))
    g,e=book((work/"hw6.ipynb").read_bytes())
    k,t=book(fixed(10,".ipynb"))
    assert g["sha256"]=="3899318e6d62b63d37d07ed6d10e8deda2f3f890c45a22a7472b14743ca4b07b"
    assert [len(x) for x in (c,e,t)]==[26,28,34]
    assert [len(q["pictures"]) for q in (f,g,k)]==[6,2,5]
    result=dict(python=platform.python_version(),torch=torch.__version__,pymupdf=fitz.VersionBind,
                commit=source["commit"],driver=h(Path(__file__).read_bytes()),pdf={n:files(n) for n in (6,10)},
                hw6=f,course6=g,hw10=k,compare=compare(c,e),hw6_directory=directory(),hw10_files=data10(t),
                cpu=scalar_checks(),scope="Published assignments and retained outputs. No classroom run or submission.")
    (out/(Path(__file__).stem+".json")).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",
                                                   encoding="utf8",newline="\n")
    print(result["hw6_directory"],result["hw10_files"],result["cpu"])
