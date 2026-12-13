"""One CPU update on small real batches. No external code, pretrained weights, test labels or submissions."""
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
from zipfile import ZipFile

import cv2
import numpy as np
import PIL
from PIL import Image
import torch
from torch import nn
from torch.utils.data import DataLoader
import torchvision
from torchvision import transforms as T


root = Path(__file__).resolve().parents[2]
assets = root/".references/leedl-adaptation-20261213"
manifest = root/"research/manifests/leedl-hw11-20261213.json"
seed = 1103


def h(raw):
    return sha256(raw).hexdigest()


def checked(file, digest):
    b=file.read_bytes()
    assert h(b)==digest
    return b


def layers(cells):
    # Compare literal layer declarations only. Do not execute any notebook statement.
    names={"FeatureExtractor":"features","LabelPredictor":"label","DomainClassifier":"domain"}
    kinds={k.__name__:k for k in (nn.Conv2d,nn.BatchNorm2d,nn.ReLU,nn.MaxPool2d,nn.Linear,nn.BatchNorm1d)}
    arch={}
    for cls in ast.parse("".join(cells[11]["source"])).body:
        assert isinstance(cls,ast.ClassDef)
        block,=[x for x in ast.walk(cls) if isinstance(x,ast.Call) and ast.unparse(x.func)=="nn.Sequential"]
        args=[]
        for call in block.args:
            assert not call.keywords and ast.unparse(call.func).startswith("nn.")
            values=tuple(ast.literal_eval(v) for v in call.args)
            assert all(type(n)==int and 1<=n<=512 for n in values)
            args.append((kinds[call.func.attr],values))
        arch[names[cls.name]]=args
    return arch


def model(arch):
    return {k:nn.Sequential(*(op(*args) for op,args in specs)) for k,specs in arch.items()}


def batches():
    # Replay the number of IDs actually paired, with separately seeded shuffles.
    def loader(n,offset):
        return DataLoader(range(n),batch_size=32,shuffle=True,generator=torch.Generator().manual_seed(seed+offset))
    left,right=loader(5000,0),loader(100000,1)
    steps=list(zip(left,right))
    source,target=[torch.cat(side) for side in zip(*steps)]
    assert len(steps)==157 and source.unique().numel()==len(source)==5000
    assert target.unique().numel()==len(target)==5024
    assert [len(x) for x in steps[-1]]==[8,32]
    return dict(loader_batches=[len(left),len(right)],paired=len(steps),source=len(source),target=len(target),
                last=[len(x) for x in steps[-1]],target_ids_sha256=h(target.numpy().tobytes()),
                target_unpaired=100000-len(target),inference_batches=[100000//128,100000%128])


def views(z):
    def photo(k):
        with Image.open(BytesIO(z.read("real_or_drawing/"+k+".bmp"))) as im:
            return im.convert("RGB")
    src=T.Compose([T.Grayscale(),T.Lambda(lambda im:cv2.Canny(np.array(im),170,300)),T.ToPILImage(),
                   T.RandomHorizontalFlip(),T.RandomRotation(15,fill=(0,)),T.ToTensor()])
    target=T.Compose([T.Grayscale(),T.Resize((32,32)),T.RandomHorizontalFlip(),
                      T.RandomRotation(15,fill=(0,)),T.ToTensor()])
    stable=T.Compose([T.Grayscale(),T.Resize((32,32)),T.ToTensor()])
    labels=torch.arange(8)
    photos=[photo(f"train_data/{i}/{500*i}") for i in labels.tolist()]
    drawings=[photo(f"test_data/0/{i:05d}") for i in range(32)]
    mix=torch.stack([src(x) for x in photos]+[target(x) for x in drawings])
    domains=torch.zeros(40,1)
    domains[:8]=1
    def repeat(transform):
        return torch.stack([transform(im) for im in drawings[:10]])
    random_a,random_b=repeat(target),repeat(target)
    steady_a,steady_b=repeat(stable),repeat(stable)
    assert torch.equal(steady_a,steady_b)
    return mix,labels,domains,(random_a,random_b,steady_a,steady_b)


def norm(parameters):
    return torch.linalg.vector_norm(torch.stack([p.grad.norm() for p in parameters])).item()


def step(arch,batch):
    torch.manual_seed(seed)
    nets=model(arch)
    counts={k:sum(t.numel() for t in net.parameters()) for k,net in nets.items()}
    f,c,d=(nets[k] for k in ("features","label","domain"))
    x,y,domain,probes=batch
    opt={k:torch.optim.Adam(net.parameters()) for k,net in nets.items()}
    bce,ce=nn.BCEWithLogitsLoss(),nn.CrossEntropyLoss()
    features=f(x).squeeze()
    assert list(features.shape)==[40,512]
    before=bce(d(features.detach()),domain)
    before.backward()
    assert all(p.grad is None for net in (f,c) for p in net.parameters())
    opt["domain"].step()
    saved=[p.detach().clone() for p in d.parameters()]
    grads=[p.grad.clone() for p in d.parameters()]
    source=ce(c(features[:len(y)]),y)
    after=bce(d(features),domain)
    # With the updated domain network held fixed, check the gradient sign at the features.
    task_grad,adv_grad=[torch.autograd.grad(loss,features,retain_graph=True)[0] for loss in (source,after)]
    assert torch.count_nonzero(task_grad[len(y):])==0 and adv_grad[len(y):].norm()>0
    features.retain_grad()
    loss=source-0.1*after
    loss.backward()
    err=(features.grad-(task_grad-0.1*adv_grad)).abs().max().item()
    assert err<1e-6 and norm(f.parameters())>0 and norm(c.parameters())>0
    extra=max((p.grad-g).abs().max().item() for p,g in zip(d.parameters(),grads,strict=True))
    assert extra>0
    opt["features"].step()
    opt["label"].step()
    assert all(torch.equal(p,a) for p,a in zip(d.parameters(),saved,strict=True))
    for optimizer in opt.values():
        optimizer.zero_grad(set_to_none=True)
    updates={k:[int(layer.num_batches_tracked) for layer in net if isinstance(layer,(nn.BatchNorm1d,nn.BatchNorm2d))]
             for k,net in nets.items()}
    assert updates["features"]==[1]*5 and all(n==2 for n in updates["domain"])
    f.eval()
    c.eval()
    with torch.no_grad():
        single=f(x[:1])
        assert single.squeeze().shape==(512,) and single.flatten(1).shape==(1,512)
        pred=[c(f(probe).flatten(1)) for probe in probes]
    def changes(a,b):
        return int((a!=b).flatten(1).any(dim=1).sum())
    checks=[]
    for i in (0,2):
        checks.append(dict(changed_inputs=changes(*probes[i:i+2]),changed_logits=changes(*pred[i:i+2]),
                           changed_top1=int((pred[i].argmax(1)!=pred[i+1].argmax(1)).sum())))
    assert checks[0]["changed_inputs"]>0 and checks[1]==dict(changed_inputs=0,changed_logits=0,changed_top1=0)
    return dict(params=counts,losses=dict(domain_before=before.item(),domain_after=after.item(),
                label=source.item(),combined=loss.item()),gradient_max_error=err,
                second_domain_gradient_max_delta=extra,second_domain_parameter_change=False,
                bn_updates=updates,squeeze_single=list(single.squeeze().shape),
                flatten_single=list(single.flatten(1).shape),random=checks[0],deterministic=checks[1])


def main():
    torch.set_num_threads(1)
    cv2.setNumThreads(1)
    torch.manual_seed(seed)
    report=json.loads(manifest.read_bytes())
    paths={"fixed":root/".references/datawhalechina/leedl-tutorial/Homework/HW11_Adaptation/HW11-Adaptation.ipynb",
           "syllabus":assets/"hw11.ipynb","slides":assets/"slides.ipynb"}
    designs={}
    for k,path in paths.items():
        cells=json.loads(checked(path,report["notebooks"][k]["sha256"]))["cells"]
        designs[k]=layers(cells)
    assert designs["syllabus"]==designs["slides"]
    for k in ("features","label"):
        assert designs["fixed"][k]==designs["syllabus"][k]
    assert designs["fixed"]["domain"][:-1]==designs["syllabus"]["domain"][:-4]
    assert designs["fixed"]["domain"][-1]==designs["syllabus"]["domain"][-1]
    assert designs["syllabus"]["domain"][-4:-1]==[(nn.Linear,(512,512)),(nn.BatchNorm1d,(512,)),(nn.ReLU,())]
    ids=batches()
    data=assets/"real_or_drawing.zip"
    checked(data,report["archive"]["sha256"])
    with ZipFile(data) as z:
        batch=views(z)
    result={k:step(designs[k],batch) for k in ("fixed","syllabus")}
    assert result["fixed"]["params"]==dict(features=2142336,label=530442,domain=791553)
    assert result["syllabus"]["params"]==dict(features=2142336,label=530442,domain=1055233)
    proof=dict(python=platform.python_version(),torch=torch.__version__,torchvision=torchvision.__version__,
               numpy=np.__version__,cv2=cv2.__version__,pillow=PIL.__version__,threads=1,seed=seed,
               driver=h(Path(__file__).read_bytes()),source=h(manifest.read_bytes()),paired_training_ids=ids,
               measurement_batch=h(batch[0].numpy().tobytes()),measurements=result,
               scope="One CPU update per architecture with a constructed 8 + 32 batch. Ten paired evaluation inputs. No target labels or benchmark.")
    out=manifest.with_name(Path(__file__).stem+".json")
    out.write_text(json.dumps(proof,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
