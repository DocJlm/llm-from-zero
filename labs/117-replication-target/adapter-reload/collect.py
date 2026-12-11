"""Optional fresh CPU collection from two pinned class definitions and one pinned state filter."""
import argparse
import ast
from hashlib import sha1,sha256
from io import BytesIO
import json
import math
from pathlib import Path
import platform
from urllib.request import urlopen

import replay as r


def sources(folder,plan,fetch):
    if fetch:
        folder.mkdir(parents=True,exist_ok=False)
    for path,(size,blob,expected) in plan["pins"].items():
        local=folder/Path(path).name
        if fetch:
            with urlopen(plan["url"]+path,timeout=45) as reply:
                assert reply.status==200
                raw=reply.read(size+1)
            with local.open("xb") as f:
                f.write(raw)
        raw=local.read_bytes()
        assert len(raw)==size and sha256(raw).hexdigest()==expected
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob


def definitions(folder,torch):
    from typing import Dict
    scope=dict(torch=torch,nn=torch.nn,math=math,F=torch.nn.functional,Dict=Dict)
    for filename,names in [("layers.py",["LoRALayer","Linear"]),("utils.py",["lora_state_dict"])]:
        mod=ast.parse((folder/filename).read_bytes())
        defs=[n for n in mod.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
        assert [n.name for n in defs]==names
        exec(compile(ast.Module(body=defs,type_ignores=[]),filename,"exec"),scope)
    return scope["Linear"],scope["lora_state_dict"]


def save_read(torch,state,path):
    data=BytesIO()
    torch.save(state,data)
    with path.open("xb") as out:
        out.write(data.getvalue())
    assert r.digest(path)==sha256(data.getvalue()).hexdigest()
    value=torch.load(BytesIO(path.read_bytes()),weights_only=True,map_location="cpu")
    assert value.keys()==state.keys() and all(torch.equal(value[k],v) for k,v in state.items())
    return value


def run(torch,Linear,subset,row,case,plan,directory):
    directory.mkdir()
    dtype=getattr(torch,case["dtype"])
    def array(data):
        return torch.tensor([[float(c) for c in v] for v in data],dtype=dtype)
    x,w,a,b=[array(row[n]) for n in ("X","W","A","B")]
    bias=torch.tensor(list(map(float,row["bias"])),dtype=dtype)
    physical=w.T.contiguous() if case["fan_in_fan_out"] else w
    def new_layer():
        return Linear(w.shape[1],w.shape[0],r=row["rank"],lora_alpha=row["alpha"],
                      lora_dropout=0,fan_in_fan_out=case["fan_in_fan_out"],
                      merge_weights=case["merge_weights"],bias=True).to(dtype=dtype)
    def put_base(layer):
        layer.weight.copy_(physical)
        layer.bias.copy_(bias)
    src=new_layer()
    put_base(src)
    src.lora_A.copy_(a)
    src.lora_B.copy_(b)
    early=src.state_dict()
    clone=early["weight"].clone()
    src.train(case["save_mode"]=="train")
    saved=src.state_dict()
    small=subset(src,bias="none")
    source=src(x)
    assert source.dtype==dtype
    info=dict(case=case,merged=src.merged,source=source.tolist(),keys=sorted(saved),adapter_keys=sorted(small),
              shares_storage=early["weight"].data_ptr()==src.weight.data_ptr(),
              live_changed=not torch.equal(early["weight"],clone),clone_unchanged=torch.equal(physical,clone),runs={})
    reference=r.predict(r.exact(row),case["dtype"])
    for path in plan["paths"]:
        if path=="dense":
            layer=torch.nn.Linear(w.shape[1],w.shape[0],bias=True,dtype=dtype)
            state=dict(weight=saved["weight"].T.contiguous() if case["fan_in_fan_out"] else saved["weight"],
                       bias=saved["bias"])
        else:
            layer=new_layer()
            state=saved
            if path in ("adapter","wrong"):
                put_base(layer)
                if path=="wrong":
                    layer.weight[0,0]+=1
                state=small
        loaded=save_read(torch,state,directory/(path+".pt"))
        strict=path in ("dense","full")
        keys=layer.load_state_dict(loaded,strict=strict)
        observations=[]
        for op in plan["operations"]:
            if op.startswith("eval"):
                layer.eval()
            elif op.startswith("train"):
                layer.train()
            y=layer(x)
            assert y.dtype==dtype and y.shape==source.shape and torch.isfinite(y).all()
            actual=y.tolist()
            observations.append(dict(operation=op,merged=getattr(layer,"merged",None),output=actual,
                within=r.compare(actual,reference,plan["tolerance"][case["dtype"]])))
        info["runs"][path]=dict(strict=strict,missing=sorted(keys.missing_keys),
            unexpected=sorted(keys.unexpected_keys),observations=observations)
    return info


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--fetch-only",action="store_true")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    plan,fixtures=r.sources()
    if args.fetch_only:
        if args.out:
            parser.error("Do not pass --out for fetching")
        sources(args.source,plan,True)
        print("Verified source and license. No upstream code executed.")
        return
    if not args.out or args.out.exists():
        parser.error("Choose a new --out directory")
    sources(args.source,plan,False)
    import torch
    torch.manual_seed(plan["runtime"]["seed"])
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    runtime=dict(torch=str(torch.__version__),seed=torch.initial_seed(),threads=torch.get_num_threads(),
                 device=str(torch.empty(0).device),deterministic=torch.are_deterministic_algorithms_enabled())
    assert runtime==plan["runtime"],runtime
    Linear,subset=definitions(args.source,torch)
    args.out.mkdir(parents=True,exist_ok=False)
    groups=[]
    def write(file,data):
        with file.open("x",encoding="utf8",newline="\n") as stream:
            print(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")),file=stream)
    with torch.no_grad():
        for i,case in enumerate(r.cases(plan)):
            directory=args.out/str(i)
            entry=run(torch,Linear,subset,fixtures[case["fixture"]],case,plan,directory)
            write(directory/"group.json",entry)
            groups.append(entry)
    report=args.out/"results.json"
    write(report,dict(collector=r.digest(Path(__file__)),plan=r.digest(r.PLAN),challenge=r.digest(r.CHALLENGE),
          runtime=runtime,python=platform.python_version(),upstream=plan["pins"],groups=groups))
    print(r.digest(report))
    print(r.replay(report)["totals"])


if __name__=="__main__":
    main()
