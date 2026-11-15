"""Run one frozen Lab109 G construction gate without optimizer updates."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

import numpy as np
from packaging.utils import parse_wheel_filename
import PIL
import torch
from torch.nn import functional as F

from b_models import construct, seeded

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def tensor_sha(x):
    return hashlib.sha256(x.detach().contiguous().numpy().tobytes()).hexdigest()


def run(job,out,wheels):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    if sys.version_info[:2]!=(3,12) or (torch.__version__,np.__version__,PIL.__version__)!=("2.9.1+cpu","1.26.4","12.0.0"):
        raise ValueError("Use the Lab109 CPU environment addendum")
    plan=next(j for j in read(LAB/"b-plan-v1.json")["jobs"] if j["id"]==job)
    assert plan["group"]=="G" and plan["batch"]==2 and plan["optimizer_updates"]==0
    route=plan["route"]
    layout=read(LAB/"b-layout-v1.json")["models"]
    design=read(LAB/"b-design-v1.json")
    report=ROOT/design["material_report"]["path"]
    assert digest(report)==design["material_report"]["sha256"]
    material=report.parent
    artifacts={Path(a["path"]).name:a for a in read(report)["artifacts"]}
    for name in ("train.npy","train.jsonl"):
        assert digest(material/name)==artifacts[name]["sha256"]
    origins=[json.loads(line) for line in (material/"train.jsonl").read_bytes().splitlines()]
    ids=[0,215]
    selected=[origins[i] for i in ids]
    pixels=np.load(material/"train.npy",allow_pickle=False)[ids]
    for row,image in zip(selected,pixels,strict=True):assert hashlib.sha256(image.tobytes()).hexdigest()==row["pixel_sha256"]
    image=torch.from_numpy(pixels).permute(0,3,1,2).contiguous().float()/127.5-1
    attrs=torch.tensor([[r[k+"_index"] for k in ("color","shape","position")] for r in selected])
    k=torch.tensor([0,255])
    drop=torch.tensor([False,True])
    first=route in {"AE","KL","VQ"}
    model=construct(route,101,layout)
    fixed={"images":image,"attributes":attrs}
    if route=="KL":
        fixed["posterior"]=torch.randn(2,4,8,8,generator=seeded("stream","KL",101,"posterior"))
    if not first:
        clean=image if route=="PIX-denoiser" else torch.linspace(-1,1,512).reshape(2,4,8,8)
        eps=torch.randn(clean.shape,generator=seeded("G",route,101,"probe_noise"))
        abar=(1-torch.linspace(.0001,.1,256,dtype=torch.float64)).cumprod(0)[k].float().view(2,1,1,1)
        fixed.update(x=abar.sqrt()*clean+(1-abar).sqrt()*eps,noise=eps,t_index=k,drop=drop)
    def evaluate(net):
        if first:
            pred,loss,terms,values=net(image,fixed.get("posterior"))
            assert pred.shape==image.shape and values["latent"].shape==(2,4,8,8)
            return pred,loss,terms,values
        pred=net(fixed["x"],k,attrs,drop)
        assert pred.shape==fixed["x"].shape
        loss=F.mse_loss(pred,eps)
        return pred,loss,{"noise_mse":loss},{}
    pred,loss,terms,values=evaluate(model)
    assert torch.isfinite(loss)
    controls={}
    if route=="VQ":
        table=model.codebook.weight
        recon_grad=torch.autograd.grad(terms["reconstruction"],table,allow_unused=True,retain_graph=True)[0]
        assert recon_grad is None
        commit_grad=torch.autograd.grad(terms["commitment"],table,allow_unused=True,retain_graph=True)[0]
        assert commit_grad is None
        code_grad=torch.autograd.grad(terms["codebook"],table,retain_graph=True)[0]
        counts=torch.bincount(values["indices"].flatten(),minlength=64)
        assert counts.sum()==128 and torch.all(code_grad[counts==0]==0)
        controls=dict(code_counts=counts.tolist(),codebook_receives_reconstruction_grad=False,
                      codebook_receives_commitment_grad=False,active_codes=int((counts>0).sum()))
    if not first:
        assert torch.count_nonzero(pred)==0
        tokens=model.condition(attrs,drop)
        blank=model.condition(attrs.flip(0),torch.ones(2,dtype=torch.bool))
        assert torch.equal(tokens[1],blank[1]) and not torch.equal(tokens[0],blank[0])
        controls=dict(null_token_shape=list(tokens[1].shape),attention_rows=(fixed["x"].shape[-1]//2)**2,
                      initial_prediction_all_zero=True,latent_input_source="fixed linear diagnostic" if route=="LAT-denoiser" else None)
    loss.backward()
    parameters=[]
    for name,p in model.named_parameters():
        g=p.grad
        assert g is not None and torch.isfinite(g).all(),name
        parameters.append(dict(name=name,shape=list(p.shape),sha256=tensor_sha(p),
                          gradient_sha256=tensor_sha(g),gradient_norm=float(g.norm())))
    checkpoint=out/"model.pt"
    torch.save(model.state_dict(),checkpoint)
    new=construct(route,303,layout)
    new.load_state_dict(torch.load(checkpoint,weights_only=True,map_location="cpu"),strict=True)
    assert all(torch.equal(x,y) for x,y in zip(model.parameters(),new.parameters(),strict=True))
    with torch.inference_mode():
        pred2,loss2,_,values2=evaluate(new.eval())
    assert torch.equal(pred,pred2) and torch.equal(loss,loss2)
    assert all(torch.equal(x,values2[name]) for name,x in values.items())
    np.savez_compressed(out/"probe.npz",**{name:x.detach().numpy() for name,x in {**fixed,**values,"output":pred}.items()})
    versions={"torch":str(torch.__version__),"numpy":np.__version__,"pillow":PIL.__version__}
    wheel_hashes={}
    for p in sorted(wheels.glob("*.whl")):
        name,version,_,_=parse_wheel_filename(p.name)
        if name in versions and str(version)==versions[name]:
            wheel_hashes[name]={"file":p.name,"sha256":digest(p)}
    assert wheel_hashes.keys()==versions.keys()
    result=dict(job=job,route=route,seed=101,batch=2,optimizer_updates=0,source_rows=[r["id"] for r in selected],
          environment=dict(python=platform.python_version(),base_executable_sha256=digest(Path(sys._base_executable)),
                           os=platform.platform(),versions=versions,wheels=wheel_hashes,threads=1,device="cpu",dtype="float32"),
          sources={p.name:digest(p) for p in (Path(__file__),LAB/"b_models.py",LAB/"b-plan-v1.json",LAB/"b-layout-v1.json",LAB/"b-design-v1.json")},
          material_report_sha256=digest(report),parameters=sum(p.numel() for p in model.parameters()),tensors=len(parameters),
          parameter_checks=parameters,loss=float(loss.detach()),terms={n:float(t.detach()) for n,t in terms.items()},
          controls=controls,identical_reload=True,output_sha256=tensor_sha(pred),checkpoint_sha256=digest(checkpoint),passed=True)
    assert result["parameters"]==layout[route]["parameters"] and result["tensors"]==layout[route]["tensors"]
    (out/"report.json").write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(job,result["parameters"],result["tensors"],result["loss"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job",required=True,choices=[r["id"] for r in read(LAB/"b-plan-v1.json")["jobs"] if r["group"]=="G"])
    p.add_argument("--wheels",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if a.out.exists():p.error("Choose a new output directory")
    with TemporaryDirectory(dir=a.out.parent) as tmp:
        staging=Path(tmp)/"gate"
        staging.mkdir()
        run(a.job,staging,a.wheels)
        staging.rename(a.out)
