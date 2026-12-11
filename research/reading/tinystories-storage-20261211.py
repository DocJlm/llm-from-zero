"""Account for the two publisher-pinned files as data only. Never deserialize their Python objects."""
from collections import Counter
from hashlib import sha256
import json
from math import prod
from pathlib import Path
from pickletools import genops
from struct import unpack
import sys
from zipfile import ZipFile, ZIP_STORED

ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/".references/tinystories-records-20261211"
OLD=ROOT/".references/tinystories-primary-v2"
FACTS=ROOT/"labs/125-tinystories-audit/facts-v1.json"
PINS={"TinyStories-1M":"07f9609ea882b8163ff3b23d40e2b82cb715d409631beb15c84b164f3877dae7",
      "TinyStories-Instruct-1M":"1424eb5d86382f74a80bb41f0b61eebbaff614a51c615bd51e51272467b54e3b"}


def digest(data):
    return sha256(data).hexdigest()


def describe(data):
    # Read the fixed metadata grammar. Treat GLOBAL, REDUCE and persistent IDs as
    # literal markers. Nothing named by the archive is imported or called.
    assert digest(data)=="ad11cd9c3d0680599b7e18f8301be14fc5e4fcbfd8eb47137ec66636a5f5bbc4"
    ops=list((op.name,v) for op,v,_ in genops(data))
    assert ops[:4]==[("PROTO",2),("EMPTY_DICT",None),("BINPUT",0),("MARK",None)]
    assert ops[-2:]==[("SETITEMS",None),("STOP",None)]
    values=[]
    memo={}
    for op,arg in ops[4:-2]:
        if op in ("BINPUT","LONG_BINPUT"):
            assert arg not in memo
            memo[arg]=values[-1]
        elif op=="BINGET":
            assert arg in (2,3,4,10,42)
            values.append(memo[arg])
        elif op in ("BININT","BININT1","BININT2"):
            values.append(("int",arg))
        else:
            values.append((op,arg))
    tokens=iter(values)
    def take(key):
        op,v=next(tokens)
        assert op==key,(op,v,key)
        return v
    def shape():
        op,n=next(tokens)
        if op=="EMPTY_TUPLE":
            return []
        if op=="MARK":
            items=[take("int") for _ in range(4)]
            take("TUPLE")
            return items
        assert op=="int"
        op,m=next(tokens)
        if op=="TUPLE1":
            return [n]
        assert op=="int"
        take("TUPLE2")
        return [n,m]
    specs={}
    for index in range(124):
        name=take("BINUNICODE")
        assert name not in specs and take("GLOBAL")=="torch._utils _rebuild_tensor_v2"
        take("MARK")
        take("MARK")
        assert take("BINUNICODE")=="storage"
        kind=take("GLOBAL")
        assert kind in ("torch FloatStorage","torch BoolStorage")
        assert take("BINUNICODE")==str(index) and take("BINUNICODE")=="cuda:0"
        size=take("int")
        take("TUPLE")
        take("BINPERSID")
        assert take("int")==0
        dims=shape()
        step=shape()
        assert size==prod(dims) and step==[prod(dims[i+1:]) for i in range(len(dims))]
        take("NEWFALSE")
        assert take("GLOBAL")=="collections OrderedDict"
        for x in ("EMPTY_TUPLE","REDUCE","TUPLE","REDUCE"):
            take(x)
        specs[name]=dict(index=index,storage=kind,shape=dims,stride=step,elements=size)
    assert next(tokens,None) is None
    return specs


def expected():
    dims={"transformer.wte.weight":[50257,64],"transformer.wpe.weight":[2048,64],
          "transformer.ln_f.weight":[64],"transformer.ln_f.bias":[64]}
    for layer in range(8):
        prefix=f"transformer.h.{layer}."
        for ln in ["ln_1","ln_2"]:
            for p in ["weight","bias"]:
                dims[prefix+ln+"."+p]=[64]
        for proj in ["q","k","v","out"]:
            dims[prefix+"attn.attention."+proj+"_proj.weight"]=[64,64]
        dims[prefix+"attn.attention.out_proj.bias"]=[64]
        dims[prefix+"mlp.c_fc.weight"]=[256,64]
        dims[prefix+"mlp.c_fc.bias"]=[256]
        dims[prefix+"mlp.c_proj.weight"]=[64,256]
        dims[prefix+"mlp.c_proj.bias"]=[64]
    return dims


def mask(width):
    # At query row i, admit j in [max(0,i-width+1),i].
    rows=[]
    for i in range(2048):
        count=min(i+1,width)
        rows.append(bytes(i+1-count)+b"\x01"*count+bytes(2047-i))
    return b"".join(rows)


def inspect(name,raw_sha):
    binfile=DIR/(name+".bin")
    meta=json.loads(binfile.with_suffix(".json").read_bytes())
    item,=[r for r in json.loads(FACTS.read_bytes())["models"] if r["repository"]=="roneneldan/"+name]
    url="https://huggingface.co/"+item["repository"]+"/resolve/"+item["revision"]+"/pytorch_model.bin"
    expected_file=item["declared_weight_file"]
    assert meta["url"]==url and meta["status"]==200
    assert digest(binfile.read_bytes())==raw_sha==expected_file["sha256"]==meta["sha256"]
    assert binfile.stat().st_size==expected_file["bytes"]==meta["size"]==48578813
    config=(OLD/"models"/name/"config.json").read_bytes()
    assert digest(config)==item["config_sha256"]
    cfg=json.loads(config)
    attention=cfg["attention_layers"]
    assert attention==["global","local"]*4 and cfg["window_size"]==256
    assert [cfg[k] for k in ("hidden_size","num_layers","max_position_embeddings","vocab_size","num_heads")]==[64,8,2048,50257,16]
    makes={"global":mask(2048),"local":mask(256)}
    shapes=expected()
    tensor_hashes={}
    masks=[]
    with ZipFile(binfile) as z:
        assert len(set(z.namelist()))==len(z.infolist())==126
        assert all(f.compress_type==ZIP_STORED for f in z.infolist())
        assert z.read("pytorch_model/version")==b"3\n"
        header=z.read("pytorch_model/data.pkl")
        specs=describe(header)
        counts=Counter()
        for field,spec in specs.items():
            data=z.read("pytorch_model/data/"+str(spec["index"]))
            assert len(data)==spec["elements"]*(4 if spec["storage"]=="torch FloatStorage" else 1)
            if field in shapes:
                assert spec["shape"]==shapes[field] and spec["storage"]=="torch FloatStorage"
                role="parameter"
            elif field.endswith(".attn.attention.masked_bias"):
                assert spec["shape"]==[] and unpack("<f",data)==(-1e9,)
                role="scalar_buffer"
            else:
                assert field.endswith(".attn.attention.bias") and spec["shape"]==[1,1,2048,2048]
                assert spec["storage"]=="torch BoolStorage"
                layer=int(field.split(".")[2])
                assert data==makes[attention[layer]]
                masks.append([layer,attention[layer],data.count(b"\x01")])
                role="mask"
            spec["role"]=role
            counts[role]+=len(data)
            tensor_hashes[field]=digest(data)
        assert set(shapes)=={key for key,s in specs.items() if s["role"]=="parameter"}
        assert sorted(r[0] for r in masks)==list(range(8))
        assert counts==dict(parameter=3745984*4,mask=8*2048**2,scalar_buffer=32)
        counts["metadata"]=len(header)
        counts["version"]=2
        assert sum(counts.values())==sum(i.file_size for i in z.infolist())
        counts["container"]=binfile.stat().st_size-sum(counts.values())
        assert counts["container"]==24554
    return dict(download=meta,config=digest(config),bytes=dict(counts),metadata=digest(header),
                masks=masks,sha256=tensor_hashes),specs


def audit():
    source=json.loads((ROOT/"research/manifests/tinystories-implementation-v1.json").read_bytes())
    files=[]
    for item in source["files"]:
        if item["path"].endswith("/modeling_gpt_neo.py"):
            assert digest((ROOT/item["path"]).read_bytes())==item["sha256"]
            files.append(dict(commit=item["commit"],url=item["url"],sha256=item["sha256"]))
    assert len(files)==2 and files[0]["sha256"]==files[1]["sha256"]
    (a,info),(b,other)=[inspect(k,v) for k,v in PINS.items()]
    assert info==other and a["bytes"]==b["bytes"] and a["metadata"]==b["metadata"]
    identical=[k for k in info if a["sha256"][k]==b["sha256"][k]]
    assert set(identical)=={k for k,v in info.items() if v["role"]!="parameter"}
    return dict(checker=digest(Path(__file__).read_bytes()),facts=digest(FACTS.read_bytes()),implementation=files,
                files=dict(zip(PINS,[a,b])),specifications=info,same_payloads=identical,
                different_parameter_arrays=len(info)-len(identical),forward_calls=0)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=audit()
    data=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    out=Path(__file__).with_suffix(".json")
    if sys.argv[1:]==["--write"]:
        out.write_bytes(data)
    else:
        assert not sys.argv[1:] and data==out.read_bytes()
    first=result["files"]["TinyStories-1M"]
    print(digest(data),first["bytes"],first["masks"][:2])
