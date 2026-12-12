"""Check pinned HW4 objects, then run reviewed definitions with generated tensors only."""
import ast
import base64
import copy
from hashlib import sha1, sha256
import json
import math
import os
from pathlib import Path
import random
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from torch import nn
from torch.nn.utils.rnn import pad_sequence
from torch.optim import AdamW, Optimizer
from torch.optim.lr_scheduler import LambdaLR
from torch.utils.data import DataLoader, Dataset, random_split

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/".references/datawhalechina/leedl-tutorial"
CLASSROOM = ROOT/".references/leedl-audio-20261213/hw04.ipynb"
REL = "Homework/HW4_Self-Attention/HW4_Self-Attention"
LECTURE = "https://colab.research.google.com/drive/1gC2Gojv9ov9MUQ1a1WDpVBD6FOcLZsog?usp=sharing"
LOCK = {
    "fixed":"5cbaefac5e6060153d12a7670604174b5195100f68a82799bbf711cbe923f30c",
    "slides":"9a99655b7c1493ae09a8fdac58808d46fd993ce1dfc9b8acee67e57d8485bd7a",
    "class":"1c21fc31e788159d5004faf19bb362747cbace38e0dcaa2ce1c23ea29e64f79e",
    "license":"1349a4b6148492b44f629e64eed676612e234fe9a839e4f3b277c1482c8849f1",
}


def read(path):
    return json.loads(path.read_bytes())


def checksum(b):
    return sha256(b).hexdigest()


def sources():
    m = read(ROOT/"research/manifests/datawhalechina--leedl-tutorial.json")
    assert m["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    files = {r["path"]:r for r in m["files"]}
    records = {}
    notebooks = {}
    for label,path in [("fixed",SOURCE/(REL+".ipynb")),("slides",SOURCE/(REL+".pdf")),
                       ("license",SOURCE/"LICENSE"),("class",CLASSROOM)]:
        raw = path.read_bytes()
        assert checksum(raw)==LOCK[label]
        item = dict(bytes=len(raw),sha256=LOCK[label],source=LECTURE)
        if label!="class":
            key = path.relative_to(SOURCE).as_posix()
            blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            assert blob==files[key]["blob_sha"] and len(raw)==files[key]["bytes"]
            item.update(source=f"https://github.com/{m['repository']}/blob/{m['commit']}/{key}",git_blob=blob)
        if label=="slides":
            # The PDF can be inspected using Poppler or PyMuPDF independently of Torch.
            assert raw.count(LECTURE.encode())>=1
        if path.suffix==".ipynb":
            cells = json.loads(raw)["cells"]
            notebooks[label] = cells
            item.update(cells=len(cells),outputs=sum(len(c.get("outputs",[])) for c in cells))
        records[label] = item
    assert records["fixed"]["cells"]==29 and records["class"]["cells"]==22 and records["class"]["outputs"]==0
    return records,notebooks


def text(cell):
    return "".join(cell["source"])


def code(cells,selected):
    # Select only the reviewed definitions by cell and name. No top-level shell, imports or training calls.
    space = dict(torch=torch,nn=nn,math=math,Optimizer=Optimizer,LambdaLR=LambdaLR,AdamW=AdamW,
                 random=random,json=json,os=os,Path=Path,Dataset=Dataset,DataLoader=DataLoader,
                 random_split=random_split,pad_sequence=pad_sequence)
    for index,names in selected.items():
        tree = ast.parse(text(cells[index]))
        body = [s for s in tree.body if isinstance(s,(ast.FunctionDef,ast.ClassDef)) and s.name in names]
        assert [s.name for s in body]==names
        exec(compile(ast.Module(body=body,type_ignores=[]),f"<hw4 cell {index}>","exec"),space)
    return space


def logs(cells):
    graph, = [o for o in cells[15]["outputs"] if "image/png" in o.get("data",{})]
    png = base64.b64decode("".join(graph["data"]["image/png"]))
    outputs = cells[24]["outputs"]
    assert len(outputs)==70
    rows = []
    for j in range(35):
        progress,metrics = ["".join(o["text"]) for o in outputs[2*j:2*j+2]]
        assert "796/796" in progress and f"[{j+1}/35]" in progress and f"[{j+1}/35]" in metrics
        loss,acc = re.findall(r"Valid loss: ([0-9.]+),acc: ([0-9.]+)",metrics)[0]
        saved = "Saving model" in metrics
        assert saved==(not rows or float(loss)<min(q["loss"] for q in rows))
        rows.append(dict(epoch=j+1,loss=float(loss),accuracy=float(acc),saved=saved))
    low = min(rows,key=lambda q:q["loss"])
    high = max(rows,key=lambda q:q["accuracy"])
    assert low["epoch"]==30 and high["epoch"]==34 and not high["saved"]
    assert "8000/8000" in "".join(cells[26]["outputs"][0]["text"])
    return dict(curve_sha256=checksum(png),log_cells=[24,26],epochs=len(rows),batches_per_epoch=796,
                reported_saves=sum(r["saved"] for r in rows),lowest_loss=low,highest_accuracy=high,
                inference_progress=8000)


def schedule(api,steps,lr):
    w = nn.Parameter(torch.ones(1))
    opt = torch.optim.SGD([w],lr=lr)
    sched = api["get_cosine_schedule_with_warmup"](opt,1000,steps)
    def expected(index):
        return lr*(index/1000 if index<1000 else .5*(1+math.cos(math.pi*(index-1000)/(steps-1000))))
    rates = []
    for index in range(steps):
        actual = opt.param_groups[0]["lr"]
        assert math.isclose(actual,expected(index),rel_tol=1e-11,abs_tol=1e-18)
        rates.append(actual)
        opt.step()
        sched.step()
    assert opt.param_groups[0]["lr"]==0 and rates[0]==0 and rates[-1]>0
    return dict(optimizer_calls=len(rates),first_peak_call=rates.index(max(rates))+1,peak=max(rates),
                call_1000=rates[999],last_used=rates[-1],after_last=opt.param_groups[0]["lr"])


def sample(api,folder,batch):
    train = int(56666*.9)
    valid = 56666-train
    counts = {}
    for name,length in (("train",train),("valid",valid)):
        loader = DataLoader(range(length),batch_size=batch,drop_last=True)
        ids = torch.cat(list(loader))
        assert torch.equal(ids,torch.arange(length-length%batch))
        counts[name] = dict(total=length,complete_batches=len(loader),used=len(ids),omitted=length-len(ids))
    fixture = torch.arange(397,dtype=torch.float32).reshape(-1,1).repeat(1,40)
    torch.save(fixture,folder/"fixture.pt")
    (folder/"metadata.json").write_text(json.dumps({"speakers":{"one":[{"feature_path":"fixture.pt"}]}}))
    (folder/"mapping.json").write_text(json.dumps({"speaker2id":{"one":0}}))
    ds = api["myDataset"](str(folder))
    random.seed(87)
    starts = []
    for _ in range(8):
        segment,label = ds[0]
        position = int(segment[0,0])
        assert torch.equal(segment,fixture[position:position+128]) and label.item()==0
        starts.append(position)
    assert len(set(starts))>1
    return dict(if_56666=counts,synthetic_397_frame_crop_starts=starts)


def compare_masks(api):
    trial = {}
    for seed in (17,87,203):
        torch.manual_seed(seed)
        model = api["Classifier"]().double().eval()
        first = torch.randn(5,40)
        alone = first.unsqueeze(0).double()
        other = torch.randn(11,40)
        padded,y = api["collate_batch"]([(first,torch.tensor([2])),(other,torch.tensor([1]))])
        assert y.tolist()==[2,1] and padded.shape==(2,11,40) and padded[0,5:].eq(-20).all()
        padded = padded.double()
        valid = torch.arange(11)[None,:]<torch.tensor([[5],[11]])
        layer = model.encoder_layer
        def predict(x,key,pool):
            z = (model.pre_net if hasattr(model,"pre_net") else model.prenet)(x)
            major = layer.self_attn.batch_first
            h = layer(z if major else z.transpose(0,1),src_key_padding_mask=~valid if key else None)
            h = h if major else h.transpose(0,1)
            pooled = h.mean(1) if not pool else (h*valid[:,:,None]).sum(1)/valid.sum(1)[:,None]
            return model.pred_layer(pooled)
        with torch.no_grad():
            ref = model(alone)
            reverse = model(alone.flip(1))
            flip = (ref-reverse).abs().max().item()
            assert flip<1e-11
            results = {}
            for kind,use_key,use_pool in (("neither",False,False),("keys",True,False),
                                           ("pool",False,True),("both",True,True)):
                scores = predict(padded,use_key,use_pool)
                if kind=="neither":
                    torch.testing.assert_close(scores,model(padded),atol=1e-12,rtol=1e-12)
                error = (ref[0]-scores[0]).abs().max().item()
                assert error < 1e-11 if kind=="both" else error > 1e-5
                results[kind] = error
            different = padded.clone()
            different[1] = -5*different[1]
            neighbor = (model(padded)[0]-model(different)[0]).abs().max().item()
            assert neighbor<1e-11
        trial[str(seed)] = dict(max_abs_logit_gap=results,reverse_gap=flip,same_width_neighbor_gap=neighbor)
    return trial


class Silent:
    def __init__(self,**kwargs):
        pass

    def skip(self,*args,**kwargs):
        pass

    close = update = set_postfix = write = skip


def delayed(api,folder):
    # Keep the class, AdamW, loop, CE, real validation and actual torch.save.
    # Only the final two biases can learn on this zero-initialized control.
    factory = api["Classifier"]
    def init(n_spks):
        m = factory(n_spks=n_spks)
        with torch.no_grad():
            for p in m.parameters():
                p.zero_()
            m.pred_layer[-1].bias[0] = .003
        return m

    def loaders(data_dir,batch_size,n_workers):
        assert batch_size==2 and n_workers==0
        def data(y):
            return DataLoader([(torch.zeros(3,40),y)]*2,batch_size=2)
        return data(1),data(0),2

    scores = []
    snapshots = []
    original = api["valid"]
    def record(*args):
        value = original(*args)
        scores.append(value)
        snapshots.append(copy.deepcopy(args[1].state_dict()))
        return value
    api.update(Classifier=init,valid=record,get_dataloader=loaders,tqdm=Silent)
    target = folder/"delayed.pt"
    with patch.object(torch.cuda,"is_available",return_value=False):
        api["main"](str(folder),str(target),2,0,2,1,10,10)
    saved = torch.load(target,map_location="cpu",weights_only=True)
    best = snapshots[scores.index(max(scores))]
    assert scores==[1.,0.,0.,0.,0.]
    assert all(torch.equal(saved[k],snapshots[-1][k]) for k in best)
    changed = [k for k in best if not torch.equal(saved[k],best[k])]
    assert changed==["pred_layer.2.bias"]
    frozen = folder/"frozen.pt"
    torch.save(best,frozen)
    def replay(path):
        m = factory(n_spks=2)
        m.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
        return original(loaders("",2,0)[1],m,nn.CrossEntropyLoss(),"cpu")
    assert replay(frozen)==1 and replay(target)==0
    k = changed[0]
    return dict(validation_steps=[2,4,6,8,10],scores=scores,best_step=2,serialized_at=10,
                best_bias=best[k].tolist(),delayed_bias=saved[k].tolist(),changed=changed,
                file_equals_last=True,loaded_accuracy=replay(target),independent_copy_accuracy=replay(frozen))


def run():
    objects,cells = sources()
    fixed = code(cells["fixed"],{10:["myDataset"],12:["Classifier"],16:["get_cosine_schedule_with_warmup"],
                                 22:["collate_batch"]})
    classroom = code(cells["class"],{5:["myDataset"],7:["collate_batch"],9:["Classifier"],
                                     11:["get_cosine_schedule_with_warmup"],13:["model_fn"],15:["valid"],
                                     17:["parse_args","main"]})
    settings = classroom["parse_args"]()
    assert [settings[k] for k in ("valid_steps","save_steps","warmup_steps","total_steps","batch_size")]==[2000,10000,1000,70000,32]
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    res = dict(driver=checksum(Path(__file__).read_bytes()),inputs=objects,torch=str(torch.__version__),
               python=sys.version.split()[0],device="cpu",source_reports=logs(cells["fixed"]))
    with TemporaryDirectory(dir=ROOT/"tmp") as tmp:
        folder = Path(tmp)
        for name,api,batch,steps in [("fixed",fixed,64,796*35),("class",classroom,32,70000)]:
            res[name] = dict(samples=sample(api,folder,batch),schedule=schedule(api,steps,.001),masks=compare_masks(api))
        res["delayed"] = delayed(classroom,folder)
    target = ROOT/"research/manifests/leedl-hw4-20261213.json"
    if target.exists():
        assert res==read(target)
    else:
        with target.open("xb") as f:
            f.write((json.dumps(res,ensure_ascii=False,indent=2)+"\n").encode())
    print(res["source_reports"],res["delayed"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    run()
