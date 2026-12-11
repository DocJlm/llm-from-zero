"""Recheck two historical checkpoint pairs on CPU. Only read files with the pinned study hashes."""
from collections import Counter
from io import BytesIO
from pathlib import Path
from pickletools import genops
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write
import torch

BASE=ROOT/"labs/121-small-lm-project/results/ddp-cpu-v2"
IDS={
    2:["1a1480abd76e7a9ba818edf93685d75afce82c8a24b10e88f66c7640ec2a9246"]*2,
    4:["f2d12f4ef883f3904dcdbbfd72c3246b2fe43463c63934a94be9fbc47cf81221",
       "a7bb0a37fecef8f0651a428b9dd10074a225d4bcd7c8708f282c9f09af69bcd0"]
}


def compare(a,b,out):
    assert type(a) is type(b)
    if isinstance(a,torch.Tensor):
        assert a.dtype==b.dtype and a.shape==b.shape and a.stride()==b.stride()
        assert a.storage_offset()==b.storage_offset() and a.device.type==b.device.type=="cpu"
        assert a.requires_grad==b.requires_grad and torch.equal(a,b)
        out["tensors"]+=1
        out["elements"]+=a.numel()
    elif isinstance(a,dict):
        assert list(a)==list(b) and [type(x) for x in a]==[type(x) for x in b]
        for key in a:
            compare(a[key],b[key],out)
    elif isinstance(a,(list,tuple)):
        for x,y in zip(a,b,strict=True):
            compare(x,y,out)
    else:
        assert type(a) in (str,bytes,float,int,bool,type(None)) and a==b
        out["other_values"]+=1


def normalized(raw):
    # Only for these protocol-2 streams. Resolve string references and remap the remaining memo IDs.
    items=list(genops(raw))
    assert items[0][1]==2
    memo,strings,output={},Counter(),[]
    for i,(op,arg,pos) in enumerate(items):
        name=op.name
        if name in ("BINPUT","LONG_BINPUT"):
            assert arg not in memo
            if items[i-1][0].name=="BINUNICODE":
                memo[arg]=output[-1]
            else:
                memo[arg]=("reference",len(output))
                output.append(("put",len(output)))
        elif name in ("BINGET","LONG_BINGET"):
            output.append(memo[arg])
        else:
            if name=="BINUNICODE":
                strings[arg]+=1
            output.append((name,arg))
    return output,strings,len(items)


def examine(step,other):
    paths=[BASE/f/f"checkpoint-{step:06d}.pt" for f in ("continuous",other)]
    assert [digest(p) for p in paths]==IDS[step]==read(HERE/"project-sources.json")["windows"]["boundaries"][str(step)]["sha256"]
    raw=[p.read_bytes() for p in paths]
    states=[torch.load(BytesIO(r),map_location="cpu",weights_only=True) for r in raw]
    assert list(states[0])==list(states[1]) and len(states[0])==9
    totals={}
    for key,left in states[0].items():
        counts=Counter()
        compare(left,states[1][key],counts)
        totals[key]=dict(counts)
    with ZipFile(BytesIO(raw[0])) as a,ZipFile(BytesIO(raw[1])) as b:
        x,l,n=normalized(a.read("archive/data.pkl"))
        y,r,m=normalized(b.read("archive/data.pkl"))
        assert x==y
        return dict(step=step,states=totals,sha256=IDS[step],ops=[n,m],after_string_expansion=len(x),
                    added_literals=dict(r-l),removed_literals=dict(l-r))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=dict(torch=str(torch.__version__),python=sys.version.split()[0],checker=digest(Path(__file__)),
                comparisons=[examine(2,"prefix"),examine(4,"resumed")])
    write(HERE/"project-states.json",report)
    print(report["comparisons"][1])
