"""Read fixed notebook fingerprints and repeat small ROC, latent-coordinate and reduction checks on CPU."""
import ast
from base64 import b64decode
from collections import Counter
from fractions import Fraction as F
from hashlib import sha1, sha256
from io import BytesIO
from itertools import product, permutations
import json
from pathlib import Path
import platform

import fitz
from PIL import Image
import torch
from torch import nn


root=Path(__file__).resolve().parents[2]
source=root/".references/datawhalechina/leedl-tutorial"
folder="Homework/HW8_AbnormalDetect/"
work=root/".references/leedl-anomaly-20261213"
index=root/"research/manifests"
colab="https://colab.research.google.com/drive/16J23Uqkclro8zvp5Y1EXFtEWOvMA9YXC"
url="https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/Machine%20Learning%20Homework%208%20Anomaly%20Detection.pdf"


def h(b):
    return sha256(b).hexdigest()


def text(cell):
    return "".join(cell["source"])


def syntax(cell):
    t=ast.parse(text(cell))
    for x in ast.walk(t):
        if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and ast.get_docstring(x):
            x.body.pop(0)
    return h(ast.dump(t).encode())


def identify():
    spec=json.loads((index/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert spec["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    hashes={}
    for f in spec["files"]:
        if f["path"].startswith(folder):
            b=(source/f["path"]).read_bytes()
            assert len(b)==f["bytes"]
            expected="457fa19debd330f14f3399a478301dc9668f45dbc3cb249030770b6dbd4a71e8" if f["path"]==folder+"pic/HW08_model.png" else f["sha256"]
            assert h(b)==expected and sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==f["blob_sha"]
            hashes[f["path"]]=h(b)
    assert len(hashes)==3
    page=root/".references/leedl-spm-fit-20261210/course.html"
    assert h(page.read_bytes())=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    assert all(part in page.read_text("utf8") for part in (colab,url.replace("%20"," ")))
    nb=(work/"hw8.ipynb").read_bytes()
    pdf=(work/"hw8.pdf").read_bytes()
    assert h(nb)=="29129b715a9088797b669407be1076565641ab9b9d1f74f001193860630f2078"
    assert h(pdf)=="e15ea4d7e5ab57083ac67d179b83e7bddd0a463d81db0ef52ca20015ec3fe05b"
    a,b=fitz.open(source/folder/"HW08.pdf"),fitz.open(stream=pdf,filetype="pdf")
    assert len(a)==22 and len(b)==21 and "z[0] = 2 * z[0]" in a[14].get_text()
    assert all(any(link.get("uri","").startswith(colab) for link in doc[-3].get_links()) for doc in [a,b])
    pages=[]
    for i,x in enumerate(a):
        pix=x.get_pixmap()
        j=None if i==14 else i-(i>14)
        if j is not None:
            assert x.get_text()==b[j].get_text() and pix.samples==b[j].get_pixmap().samples
        pages.append([i+1,None if j is None else j+1,h(pix.samples)])
    c=json.loads((source/folder/"HW08_AbnormalDetect.ipynb").read_bytes())["cells"]
    e=json.loads(nb)["cells"]
    assert (len(c),len(e))==(28,27) and not text(c[-1]).strip()
    equal=[]
    for i,j in [(12,15),(17,17),(25,26)]:
        assert syntax(c[i])==syntax(e[j])
        equal.append([i,j,syntax(c[i])])
    assert all(f"num_epochs = {n}\n" in text(v[20]) for n,v in [(5,c),(50,e)])
    for i,d in [(8,c),(10,e)]:
        assert "".join(d[i]["outputs"][0]["text"]).splitlines()==["(100000, 64, 64, 3)","(19636, 64, 64, 3)"]
    png=b64decode("".join(c[10]["outputs"][0]["data"]["image/png"]))
    assert Image.open(BytesIO(png)).size==(722,423)
    assert Image.open(source/folder/"pic/HW08_model.png").size==(377,876)
    def cells(d):
        return dict(kinds=Counter(x["cell_type"] for x in d),hashes=[h(text(x).encode()) for x in d])
    return dict(commit=spec["commit"],fixed_files=hashes,course_pdf=url,course_colab=colab,notebook=h(nb),
                slide=h(pdf),pymupdf=fitz.VersionBind,fixed_course_page_map_rgb=pages,fixed=cells(c),
                classroom=cells(e),matched_ast=equal,grid=h(png))


def roc(scores,labels):
    p,n=sum(labels),len(labels)-sum(labels)
    assert p>0 and n>0
    tp=fp=area=0
    points=[]
    for v in sorted(set(scores),reverse=True):
        pos=sum(y for x,y in zip(scores,labels,strict=True) if x==v)
        neg=scores.count(v)-pos
        area+=F(neg*(2*tp+pos),2*n*p)
        tp+=pos
        fp+=neg
        points.append((v,fp,tp))
    pair=F(sum((2 if x>z else int(x==z)) for x,y in zip(scores,labels) if y
               for z,t in zip(scores,labels) if not t),2*n*p)
    assert area==pair
    return area,points


def ranking():
    # Hand-transcribed from the rendered tables on slides 9-11.
    s=[11383,256676,862365,152435,848171]
    y=[0,1,1,0,0]
    auc,pts=roc(s,y)
    ids=[s.index(v) for v,_,_ in pts]
    page11=[0,3,1,4,2]
    assert ids==[2,4,1,3,0] and page11==ids[::-1]
    assert [(x,y) for _,x,y in pts]==[(0,1),(1,1),(1,2),(2,2),(3,2)]
    mismatches=[]
    for j,(i,(_,fp,tp)) in enumerate(zip(page11,pts),1):
        correct=next(t[1:] for t in pts if s[i]==t[0])
        if correct!=(fp,tp):
            mismatches.append(j)
    assert mismatches==[1,2,4,5] and auc==F(5,6)
    for idx in permutations(range(5)):
        assert roc([s[i] for i in idx],[y[i] for i in idx])==(auc,pts)
    n=0
    for v in product(range(3),repeat=5):
        value,_=roc(v,y)
        assert roc(tuple(-x for x in v),y)[0]==1-value
        assert roc(tuple(x*x for x in v),y)[0]==value
        n+=1
    return dict(labels=y,order=ids,threshold_fp_tp=pts,auc=str(auc),page11_row_mismatch=mismatches,
                permutations=120,ternary_score_vectors=n)


def reduction():
    # One shared scalar controls both terms. Repeating the same input isolates the reductions.
    results=[]
    for batch in (1,2,8,32):
        w=torch.tensor(0.5,dtype=torch.float64,requires_grad=True)
        mu=w.expand(batch,1)
        lv=torch.zeros_like(mu)
        recon=(w-1).square().expand(batch,12).mean()
        kl=(mu.square()+lv.exp()-1-lv).sum()/2
        raw=recon+kl
        per_example=recon+kl/batch
        dr=torch.autograd.grad(raw,w,retain_graph=True)[0]
        de=torch.autograd.grad(per_example,w)[0]
        assert abs(dr.item()-(-1+batch/2))<1e-14 and abs(de.item()+0.5)<1e-14
        results.append(dict(batch=batch,mse=recon.item(),kl_sum=kl.item(),mixed_loss=raw.item(),
                            mixed_grad=dr.item(),per_example_loss=per_example.item(),per_example_grad=de.item()))
    return results


def state_digest(net):
    return h(b"".join(t.detach().numpy().tobytes() for t in net.state_dict().values()))


def edits(decay):
    # A small fully connected autoencoder for eight generated 8x8 intensity patterns.
    torch.manual_seed(831)
    y,x=torch.meshgrid(torch.arange(8),torch.arange(8),indexing="ij")
    basis=torch.stack([x<4,y<4,(x+y)%2==0]).flatten(1).float()*2-1
    inputs=torch.tensor(list(product((-1.,1.),repeat=3)))@basis/3
    net=nn.Sequential(nn.Linear(64,3),nn.Linear(3,64))
    opt=torch.optim.Adam(net.parameters(),lr=0.025)
    for i in range(250):
        if decay and i==120:
            opt.param_groups[0]['lr']=0.0025
        loss=(net(inputs)-inputs).square().mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    net.eval()
    with torch.no_grad():
        digest=state_digest(net)
        z=net[0](inputs)
        base=net[1](z)
        mse=(base-inputs).square().mean().item()
        if not decay:
            return dict(steps=250,lr=0.025,weights=digest,mean_squared_error=mse)
        assert mse<1e-6
        cases={}
        for key,idx in [("first_row",0),("first_coordinate",(slice(None),0)),("second_coordinate",(slice(None),1))]:
            changed=z.clone()
            changed[idx]*=2
            diff=changed-z
            out=net[1](changed)
            delta=out-base
            err=(delta-diff@net[1].weight.T).abs().max().item()
            assert err<1e-5 and state_digest(net)==digest
            rows=(delta.abs().amax(1)>1e-6).nonzero().flatten().tolist()
            assert rows==([0] if key=="first_row" else list(range(8)))
            cases[key]=dict(coordinates_touched=int(diff.count_nonzero()),rows=rows,
                            first_row_rmse=delta[0].square().mean().sqrt().item(),linear_check_max=err,
                            first_row_reconstruction=out[0].reshape(8,8).tolist())
        return dict(seed=831,steps=250,lr_by_step={1:0.025,121:0.0025},weights=digest,mean_squared_error=mse,first_latent=z[0].tolist(),
                    original=inputs[0].reshape(8,8).tolist(),reconstruction=base[0].reshape(8,8).tolist(),cases=cases)


def stochastic():
    # Independent reconstruction of the layer shapes in the notebook. No trained checkpoint.
    torch.manual_seed(823)
    def down(a,b):
        return nn.Sequential(nn.Conv2d(a,b,4,2,1),nn.ReLU())
    def up(a,b,final=False):
        return nn.Sequential(nn.ConvTranspose2d(a,b,4,2,1),nn.Tanh() if final else nn.ReLU())
    net=nn.ModuleList([nn.Sequential(down(3,12),down(12,24)),down(24,48),down(24,48),
                       nn.Sequential(up(48,24),up(24,12),up(12,3,True))]).eval()
    x=torch.linspace(-1,1,64*64*3).reshape(1,3,64,64).repeat(5,1,1,1)
    with torch.no_grad():
        u=net[0](x)
        mu,lv=net[1](u),net[2](u)
        assert mu.shape==lv.shape==(5,48,8,8) and mu.min()>=0 and lv.min()>=0
        sigma=(lv*0.5).exp()
        assert sigma.min()>=1
        def measure(eps):
            squared=(net[3](mu+eps*sigma)-x).square().flatten(1)
            score=squared.sum(1).sqrt()
            assert torch.equal(score.argsort(),squared.mean(1).argsort())
            return score
        state=torch.random.get_rng_state()
        values=torch.stack([measure(torch.randn_like(mu)) for _ in range(32)])
        torch.random.set_rng_state(state)
        replay=measure(torch.randn_like(mu))
        fixed=measure(torch.zeros_like(mu))
        assert torch.equal(replay,values[0]) and torch.equal(fixed,measure(torch.zeros_like(mu)))
        assert values.std(0).min()>0
        assert torch.allclose(fixed,fixed[0].expand_as(fixed),atol=1e-5,rtol=0)
        auc=[str(roc(s,[0,1,1,0,0])[0]) for s in values.tolist()]
        assert len(set(auc))>1
        return dict(seed=823,shape=list(mu.shape),minimum_std=sigma.min().item(),first_score=values[0].tolist(),
                    draws=32,minimum=values.min().item(),maximum=values.max().item(),rng_replay_identical=True,
                    zero_noise=fixed.tolist(),arbitrary_labels_auc_histogram=Counter(auc))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    result=dict(python=platform.python_version(),torch=torch.__version__,driver=h(Path(__file__).read_bytes()),
                source=identify(),roc=ranking(),reduction=reduction(),constant_lr=edits(False),
                latent=edits(True),stochastic=stochastic(),
                scope="No competition files, official weights or submissions. Synthetic CPU experiments only.")
    (index/(Path(__file__).stem+".json")).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",
                                                     encoding="utf8",newline="\n")
    print(result["roc"],result["stochastic"],result["latent"]["mean_squared_error"])
    print({k:v["first_row_rmse"] for k,v in result["latent"]["cases"].items()})
