"""Read two frozen HW1 sources and run their MSE aggregation on synthetic controls only."""
import ast
from contextlib import chdir, redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset, random_split

ROOT = Path(__file__).resolve().parents[2]
S = ROOT/".references/datawhalechina/leedl-tutorial"
REL = "Homework/HW1_Regression/HW1_Regression"
OTHER = ROOT/".references/leedl-regression-20261213/hw01.ipynb"
M = ROOT/"research/manifests"
LECTURE = "https://colab.research.google.com/drive/1FTcG6CE-HILnvFztEFKdauMlPKfQvm5Z#scrollTo=2jc7ZfDot2t9"
EXPECTED = {
    "fixed":"dcbcb095a548abfbb2b7ac2a9d5fad860ca47a836fcf0d39a12f2671b64b3857",
    "class":"ab68c7a31942a394b654e53d9a6d66d1bf51848eacde5267c9ee77c8fc404c16",
    "slides":"01628d76aa2240c8423b0b9e12f2063ce60166a448501a23c0661d724a80b633",
    "chart":"04f549c2f7e412dab0192af41321c8f3ec63349c99f243a2c992ea8719bb8b09",
}


def sha(raw):
    return sha256(raw).hexdigest()


def source():
    manifest = json.loads((M/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert manifest["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    locked = {r["path"]:r for r in manifest["files"]}
    notebooks,files = {},{}
    for key,path in [("fixed",S/(REL+".ipynb")),("class",OTHER),("slides",S/(REL+".pdf")),
                     ("chart",S/"Homework/HW1_Regression/pic/tensorboard.png")]:
        raw = path.read_bytes()
        assert sha(raw)==EXPECTED[key]
        info = dict(source=LECTURE,bytes=len(raw),sha256=sha(raw))
        if key!="class":
            name = path.relative_to(S).as_posix()
            identity = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            assert identity==locked[name]["blob_sha"]
            info.update(git_blob=identity,source=f"https://github.com/{manifest['repository']}/blob/{manifest['commit']}/{name}")
        if key=="slides":
            assert LECTURE.encode() in raw
        if key in ("fixed","class"):
            cells = json.loads(raw)["cells"]
            info.update(cells=len(cells),outputs=sum(len(c.get("outputs",[])) for c in cells))
            notebooks[key] = cells
        files[key] = info
    assert len(notebooks["fixed"])==29 and len(notebooks["class"])==27
    return files,notebooks


def scan(cells):
    def trace(n):
        return "".join("".join(o.get("text",[])) for o in cells[n]["outputs"])
    assert "(539, 118)" in trace(19) and "(2160, 118)" in trace(19) and "(1078, 117)" in trace(19)
    log = trace(21)
    rows = re.findall(r"Epoch \[(\d+)/3000\]: Train loss: ([.\d]+), Valid loss: ([.\d]+)\s*(Saving model[^\n]*)?",log)
    assert [int(q[0]) for q in rows]==list(range(1,len(rows)+1))
    assert sum(bool(q[3]) for q in rows)==log.count("Saving model")
    best = math.inf
    saved = []
    for step,train,valid,message in rows:
        assert math.isfinite(float(train)) and math.isfinite(float(valid))
        assert bool(message)==(float(valid)<best)
        if message:
            saved.append(int(step))
            best = float(valid)
    assert saved[-1]==len(rows)-400 and "halt the training session" in log
    assert all(after-before<=400 for before,after in zip(saved,saved[1:]))
    return dict(epochs=len(rows),training_output_blocks=len(cells[21]["outputs"]),saves=len(saved),
                min_printed_validation_loss=best,selected_epoch=saved[-1],last_loss=float(rows[-1][2]),
                patience=len(rows)-saved[-1],printed_metrics_sha256=sha(json.dumps(rows).encode()))


class Progress:
    def __init__(self,loader,**kwargs):
        self.loader = loader

    def __iter__(self):
        return iter(self.loader)

    def skip(self,*args,**kwargs):
        pass

    set_description = set_postfix = skip


class Recorder:
    def __init__(self):
        self.valid = []

    def add_scalar(self,key,value,step):
        if key=="Loss/valid":
            self.valid.append(value)


class Identity(nn.Module):
    def __init__(self):
        super().__init__()
        self.scale = nn.Parameter(torch.ones(()))

    def forward(self,x):
        return self.scale*x[:,0]


def bindings(cells):
    env = dict(Dataset=Dataset,random_split=random_split,torch=torch,np=np,nn=nn,math=math,os=os,tqdm=Progress)
    def code(i):
        return ast.parse("".join(cells[i]["source"])).body
    for n,name in [(7,"train_valid_split"),(9,"COVID19Dataset"),(15,"trainer")]:
        chosen, = [s for s in code(n) if getattr(s,"name",None)==name]
        exec(compile(ast.Module(body=[chosen],type_ignores=[]),f"<hw1 cell {n}>","exec"),env)
    cfg = ast.literal_eval(next(s.value for s in code(17) if isinstance(s,ast.Assign) and s.targets[0].id=="config"))
    assert cfg["batch_size"]==256 and cfg["early_stop"]==400 and cfg["valid_ratio"]==.2
    valid, = [s.value for s in code(19) if isinstance(s,ast.Assign) and getattr(s.targets[0],"id",None)=="valid_loader"]
    assert valid.func.id=="DataLoader" and any(k.arg=="shuffle" and ast.literal_eval(k.value) for k in valid.keywords)
    env["config"] = cfg
    return env


def trials(env):
    cfg = env["config"]
    split = env["train_valid_split"](np.arange(2699).reshape(-1,1),cfg["valid_ratio"],cfg["seed"])
    assert tuple(map(len,split))==(2160,539)
    assert sorted(np.concatenate(split).flatten().tolist())==list(range(2699))
    one = env["COVID19Dataset"]
    train = DataLoader(one(np.zeros((2,1)),np.zeros(2)),batch_size=2)
    def evaluate(x,epochs=1):
        writer = Recorder()
        env["SummaryWriter"] = lambda:writer
        batches = DataLoader(one(x,np.zeros(len(x))),batch_size=cfg["batch_size"],shuffle=epochs>1,
                             generator=torch.Generator().manual_seed(73))
        model = Identity()
        settings = dict(cfg,n_epochs=epochs,learning_rate=0.0)
        with TemporaryDirectory(dir=ROOT/"tmp") as tmp, chdir(tmp), redirect_stdout(StringIO()):
            env["trainer"](train,batches,model,settings,"cpu")
            disk = torch.load(settings["save_path"],map_location="cpu",weights_only=True)
            assert model.scale.item()==disk["scale"].item()==1.
        assert len(writer.valid)==epochs
        return writer.valid
    x = np.zeros((539,1))
    x[0] = 9.
    b = np.full((539,1),.5)
    first = evaluate(x)[0]
    last = evaluate(np.roll(x,-1,axis=0))[0]
    flat = evaluate(b)[0]
    assert math.isclose(first,81/768) and math.isclose(last,1.) and flat==.25
    assert first<flat<last and float(np.mean(x*x))<flat
    mixed = evaluate(x,128)
    assert set(mixed)=={first,last}
    return dict(split=tuple(map(len,split)),validation_ids=sha(json.dumps(split[1].flatten().tolist()).encode()),
                one_large_error=dict(exact=81/539,in_full_batch=first,in_last_batch=last),
                even_errors=flat,reshuffles=len(mixed),high_count=mixed.count(last),low_count=mixed.count(first))


def main():
    torch.set_num_threads(1)
    files,notebooks = source()
    controls = {}
    logs = {}
    for k,cells in notebooks.items():
        logs[k] = scan(cells)
        controls[k] = trials(bindings(cells))
    assert controls["fixed"]==controls["class"]
    # Exhaust all possible positions for the single nonzero squared error.
    errors = torch.eye(539,dtype=torch.float64)*9.
    per_batch = torch.stack([q.square().mean(1) for q in errors.split(256,dim=1)],dim=1)
    naive = per_batch.mean(1)
    weighted = (per_batch*torch.tensor([256,256,27])).sum(1)/539
    assert torch.equal(weighted,errors.square().mean(1))
    assert int((naive>.25).sum())==27 and not (weighted>.25).any()
    result = dict(driver=sha(Path(__file__).read_bytes()),files=files,logs=logs,controls=controls,
                  positions=len(errors),incorrect_rankings=int((naive>.25).sum()),weighted_incorrect=0,
                  python=sys.version.split()[0],torch=str(torch.__version__),numpy=np.__version__)
    raw = (json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode()
    out = M/"leedl-hw1-20261213.json"
    if out.is_file():
        assert raw==out.read_bytes()
    else:
        with out.open("xb") as f:
            f.write(raw)
    print(logs,controls["class"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
