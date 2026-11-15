"""Independently recompute CIFAR nearest neighbors, sampled time labels and per-slot random streams."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

import numpy as np
from scipy.spatial.distance import cdist
import torch
from PIL import Image


def read(path):
    return json.loads(path.read_bytes())


def check(record,archive):
    nearest=read(record/"nearest.json")
    labels=nearest["rows"]
    queries=[]
    states=[]
    for r in labels:
        route,i=r["sampler"],r["slot"]
        folder=record/"samples"/("C02-"+route)
        num=int(route[4:])
        times=list(range(999,-1,-1000//num))
        plan=read(folder/"plan.json")
        assert plan["times"]==times and plan["targets"]==times[1:]+[-1]
        source=folder/f"slot-{i:02d}"
        steps=read(source/"trace.json")
        assert [t["t"] for t in steps]==times and [t["target"] for t in steps]==times[1:]+[-1]
        with np.load(source/"states.npz") as s:
            g=torch.Generator().manual_seed(119000000+i)
            init=torch.randn((1,3,32,32),generator=g).numpy()
            assert np.array_equal(s["initial"],init) and np.array_equal(s["state_999"],init)
            if route=="ddpm1000":
                for _ in range(999):torch.randn((1,3,32,32),generator=g)
            assert np.array_equal(s["final_rng"],g.get_state().numpy())
            assert hashlib.sha256(s["final"].tobytes()).hexdigest()==steps[-1]["state_sha256"]
            with Image.open(source/"image.png") as im:image=np.array(im)
            assert np.array_equal(image,np.rint(np.clip(s["final"][0]/2+.5,0,1)*255).astype(np.uint8).transpose(1,2,0))
        queries.append(image)
        states.append(len(steps))
    def vectors(rgb):
        rgb=rgb.astype(np.float64)
        # HWC and a float mean use a different memory layout and route than the integer verifier.
        return rgb.reshape(len(rgb),-1),rgb.reshape(-1,4,8,4,8,3).mean(axis=(2,4)).reshape(len(rgb),-1)
    q=vectors(np.stack(queries))
    mins=np.full((2,len(q[0])),np.inf)
    names=[[None]*len(labels) for _ in range(2)]
    ties=np.zeros(mins.shape,dtype=np.int64)
    trained=0
    with tarfile.open(archive,"r|gz") as a:
        for entry in a:
            name=Path(entry.name).name
            if not (name.startswith("data_batch_") and name.endswith(".bin")):continue
            stream=a.extractfile(entry)
            for start in range(0,10000,256):
                rows=np.frombuffer(stream.read(3073*min(256,10000-start)),dtype=np.uint8).reshape(-1,3073)
                rgb=rows[:,1:].reshape(-1,3,32,32).transpose(0,2,3,1)
                for space,ref in enumerate(vectors(rgb)):
                    ds=cdist(q[space],ref,"sqeuclidean")
                    for j,d in enumerate(ds):
                        m=d.min()
                        if m>mins[space,j]:continue
                        hits=np.flatnonzero(d==m)
                        ident=f"{name}:{start+int(hits[0]):05d}"
                        if m<mins[space,j]:
                            mins[space,j]=m;names[space][j]=ident;ties[space,j]=len(hits)
                        else:
                            names[space][j]=min(names[space][j],ident);ties[space,j]+=len(hits)
                trained+=len(rows)
    assert trained==50000 and len(labels)==12
    for j,row in enumerate(labels):
        for space,key in enumerate(("pixel","pooled")):
            original=row[key]
            assert names[space][j]==original["id"] and ties[space,j]==original["ties"]
            assert mins[space,j]*(64**2 if space else 1)==original["squared_sum"]
            assert abs((mins[space,j]/q[space].shape[1])**.5/255-original["rms"])<1e-14
    return dict(samples=len(labels),network_calls=sum(states),reference_rows=trained,matched_nearest_indices=24,
                matched_squared_distances=24,matched_tie_counts=24,matched_final_generators=12,
                distance_implementation="float64 SciPy cdist on HWC pixels and pooled means; reference blocks of 256")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("record","cifar","out"):p.add_argument("--"+flag,type=Path,required=True)
    a=p.parse_args()
    result=check(a.record,a.cifar)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
