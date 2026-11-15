"""Find the nearest original CIFAR-10 training row in two spaces for every registered C02 output."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

import numpy as np
from PIL import Image

from c_assets import BATCHES, digest, write

CIFAR_SHA="c4a38c50a1bc5f3a1c5537f2155ab9d68f9f25eb1ed8d9ddda3db29a59bca1dd"


def reduced(x):
    return x.reshape(-1,3,4,8,4,8).sum(axis=(3,5),dtype=np.int64).reshape(-1,48)


def measure(archive,record,pairs):
    if digest(archive)!=CIFAR_SHA:raise ValueError("Unexpected CIFAR binary archive")
    queries=[]
    keys=[]
    for route in ("ddpm1000","ddim100","ddim50"):
        folder=record/("C02-"+route)
        report=json.loads((folder/"report.json").read_bytes())
        assert report["finished"]==4 and report["status"]=="completed"
        for i,r in enumerate(report["slots"]):
            assert i==r["slot"]
            with Image.open(folder/f"slot-{i:02d}"/"image.png") as image:
                image=np.asarray(image).copy()
            assert hashlib.sha256(image.tobytes()).hexdigest()==r["pixel_sha256"]
            queries.append(image.transpose(2,0,1))
            keys.append((route,i))
    q=np.stack(queries)
    features=[q.reshape(len(q),3072).astype(np.int32),reduced(q)]
    best=[[None]*len(q) for _ in features]
    scanned=0
    with tarfile.open(archive,"r|gz") as a:
        for member in a:
            name=Path(member.name).name
            if name not in BATCHES[:-1]:continue
            src=a.extractfile(member)
            for first in range(0,10000,512):
                raw=np.frombuffer(src.read(3073*min(512,10000-first)),dtype=np.uint8).reshape(-1,3073)
                x=raw[:,1:].reshape(-1,3,32,32)
                alternatives=[x.reshape(len(x),3072).astype(np.int32),reduced(x)]
                for space,(v,lookup) in enumerate(zip(features,alternatives,strict=True)):
                    # All pixel sums of squares fit int32. The sums of pooled pixels require int64.
                    d=(v*v).sum(1)[:,None]+(lookup*lookup).sum(1)[None,:]-2*(v@lookup.T)
                    assert (d>=0).all()
                    for j in range(len(q)):
                        low=int(d[j].min())
                        tied=np.flatnonzero(d[j]==low)
                        k=int(tied[0])
                        ident=f"{name}:{first+k:05d}"
                        old=best[space][j]
                        if old is not None and low>old["squared_sum"]:continue
                        count=len(tied)
                        if old is not None and low==old["squared_sum"]:
                            count+=old["ties"]
                            if old["id"]<ident:
                                old["ties"]=count
                                continue
                        best[space][j]=dict(id=ident,squared_sum=low,ties=count,label=int(raw[k,0]),pixels=x[k].copy())
                scanned+=len(x)
    assert scanned==50000
    rows=[]
    sheet=Image.new("RGB",(3*32,len(q)*32))
    for j,(route,slot) in enumerate(keys):
        row=dict(sampler=route,slot=slot)
        sheet.paste(Image.fromarray(q[j].transpose(1,2,0)),(0,32*j))
        for space,(key,width,divisor) in enumerate([("pixel",3072,255),("pooled",48,64*255)]):
            hit=best[space][j]
            rgb=hit.pop("pixels").transpose(1,2,0).copy()
            sheet.paste(Image.fromarray(rgb),(32*(space+1),32*j))
            row[key]=dict(**hit,rms=(hit["squared_sum"]/width)**.5/divisor,pixel_sha256=hashlib.sha256(rgb.tobytes()).hexdigest())
        rows.append(row)
    sheet.save(pairs)
    return dict(rows=rows,reference_rows=scanned,queries=len(q),reference_block=512,
                query_block=len(q),paired_image_pixel_sha256=hashlib.sha256(sheet.tobytes()).hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cifar","record","out","pairs"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    if a.out.exists() or a.pairs.exists():p.error("Use new destinations")
    result=measure(a.cifar,a.record,a.pairs)
    write(a.out,result)
    print(result["queries"],result["reference_rows"])
