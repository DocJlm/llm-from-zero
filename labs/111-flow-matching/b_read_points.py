"""Read archived FP64 endpoint pairs and recompute distances and 64 sliced W2 squares, standard library."""
import argparse
import ast
from hashlib import sha256
import json
import math
from pathlib import Path
import struct


LAB=Path(__file__).resolve().parent
BASE=LAB.parents[1]/"research/first-edition-review/part16-lab111/oracle-v1"
ROUTES=("G/linear/full","G/cosine/full","G/linear/bridge","M8/linear/full","M8/cosine/full","M8/linear/bridge")
METHODS=("euler","midpoint","rk4_3_8")
COUNTS={"dev":1024,"test":4096}


def load(parent,filename):
    raw=(parent/filename).read_bytes()
    record=json.loads((parent/"manifest.json").read_bytes())[filename]
    if len(raw)!=record["bytes"] or sha256(raw).hexdigest()!=record["sha256"]:
        raise ValueError("File identity mismatch: "+filename)
    return raw


def points(parent,filename,n):
    # Only the v1.0, little-endian, C-contiguous FP64 [n,2] arrays in this exercise.
    raw=load(parent,filename)
    if raw[:8]!=b"\x93NUMPY\x01\x00":
        raise ValueError("Unexpected NPY format")
    offset=10+int.from_bytes(raw[8:10],"little")
    header=ast.literal_eval(raw[10:offset].decode("ascii").strip())
    if header!=dict(descr="<f8",fortran_order=False,shape=(n,2)) or len(raw)!=offset+n*16:
        raise ValueError("Expected two coordinates per sample")
    pairs=list(struct.iter_unpack("<dd",raw[offset:]))
    if not all(math.isfinite(a) and math.isfinite(b) for a,b in pairs):
        raise ValueError("Nonfinite samples")
    return pairs


def sliced(x,y):
    scores=[]
    for j in range(64):
        a,b=math.cos(math.pi*j/64),math.sin(math.pi*j/64)
        def project(points):
            return sorted(u*a+v*b for u,v in points)
        scores.append(math.fsum((u-v)**2 for u,v in zip(project(x),project(y),strict=True))/len(x))
    return math.fsum(scores)/64


def compare(route,split,method,nfe,slot,with_projection=True):
    n=COUNTS[split]
    if route not in ROUTES or method not in METHODS or nfe not in (1,4,16,64):
        raise ValueError("Unknown path, method or budget")
    if nfe==1 and method!="euler":
        raise ValueError("One evaluation allows Euler only")
    if not 0<=slot<n:
        raise ValueError("Slot outside selected split")
    key=route.replace("/","--")
    ref=BASE/("oracle-reference--"+key)
    path=BASE/(f"oracle-sample-eval--{key}--{method}-nfe{nfe}")
    meta=json.loads(load(path,"result.json"))
    if meta["id"]!=f"oracle-sample-eval/{route}/{method}-nfe{nfe}" or meta["status"]!="completed":
        raise ValueError("Job identity mismatch")
    source=json.loads(load(path,"slots.json"))[split]
    if source!=json.loads(load(ref,"slots.json"))[split] or len(source["ids"])!=n:
        raise ValueError("Reference sample IDs differ")
    output=points(path,split+"-points.npy",n)
    fine=points(ref,split+"-fine.npy",n)
    errors=[math.dist(p,q) for p,q in zip(output,fine,strict=True)]
    recorded=meta["splits"][split]
    mean=math.fsum(errors)/n
    if abs(mean-recorded["absolute"]["mean"])>1e-12 or abs(max(errors)-recorded["absolute"]["maximum"])>1e-12:
        raise ValueError("Endpoint error mismatch")
    projection=None
    if with_projection:
        other=points(path,split+"-independent.npy",n)
        projection=sliced(output,other)
        if abs(projection-recorded["population"]["sliced_w2_squared"])>1e-11:
            raise ValueError("Projection mismatch")
    return dict(job=meta["id"],split=split,n=n,steps=nfe//(1,2,4)[METHODS.index(method)],nfe=nfe,
                slot=slot,id=source["ids"][slot],output=output[slot],fine=fine[slot],
                distance=errors[slot],mean_distance=mean,max_distance=max(errors),
                worst_slot=errors.index(max(errors)),sliced_w2_squared=projection,new_field_calls=0)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route",choices=ROUTES,default="M8/linear/full")
    parser.add_argument("--split",choices=COUNTS,default="test")
    parser.add_argument("--method",choices=METHODS,default="midpoint")
    parser.add_argument("--nfe",type=int,choices=(1,4,16,64),default=16)
    parser.add_argument("--slot",type=int,default=0)
    args=parser.parse_args()
    try:
        print(json.dumps(compare(**vars(args)),indent=2,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
