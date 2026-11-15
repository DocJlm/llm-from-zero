"""Independently replay three fixed slots of each Lab108 B04 job with scalar float64 oracle arithmetic."""
import argparse
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]/"labs/108-image-diffusion"
sys.path.insert(0,str(LAB))
from b_materials import oracle


def main(root, out):
    material=LAB/"results/b-materials-first-v1"
    schedule=json.loads((material/"schedule.json").read_bytes())
    abar=schedule["abar_including_clean"]
    beta=schedule["beta"]
    design=json.loads((LAB/"b-design-v1.json").read_bytes())["B1"]
    centers=np.asarray(design["centers"],dtype=np.float64)
    tests=np.load(material/"b1-test.npy",allow_pickle=False)
    jobs=[j for j in json.loads((LAB/"b-plan-v1.json").read_bytes())["jobs"] if j["group"]=="B04"]
    result=[]
    torch.set_num_threads(1)
    for j in jobs:
        folder=root/j["id"]
        r=json.loads((folder/"report.json").read_bytes())
        with np.load(folder/"samples.npz",allow_pickle=False) as data:
            points=data["x0"].astype(float)
            assert hashlib.sha256(data["x0"].tobytes()).hexdigest()==r["output_sha256"]
            for sample,score in ((points,r["statistics"]),(tests,r["test_reference"])):
                count=np.zeros(9,dtype=int)
                for point in sample:
                    distances=[math.dist(point,c) for c in centers]
                    nearest=int(np.argmin(distances))
                    count[nearest if distances[nearest]<=design["radius"] else 8]+=1
                assert count.tolist()==score["mode_counts_and_invalid"]
                assert 0.5*sum(abs(n/len(sample)-q) for n,q in zip(count,[.125]*8+[0.],strict=True))==score["tv"]
            slots=[0,71,2047]
            seed=10000000+j["sampling_seed"]
            def draw(s):
                return torch.randn(2048,2,generator=torch.Generator().manual_seed(s)).numpy()
            initial=draw(seed)
            assert np.array_equal(initial,data["x256"])
            xy=initial[slots].astype(float)
            steps=r["steps"]
            for t,u in zip(steps,steps[1:]):
                a,b=abar[t],abar[u]
                eps=np.stack([oracle(x,a,centers)[0] for x in xy])
                clean=(xy-math.sqrt(1-a)*eps)/math.sqrt(a)
                if u==0:xy=clean
                elif j["sampler"]=="ddpm256":
                    bt=beta[t-1]
                    xy=(bt*math.sqrt(b)*clean+(1-b)*math.sqrt(1-bt)*xy)/(1-a)+math.sqrt(bt*(1-b)/(1-a))*draw(seed+100000+t)[slots]
                else:xy=math.sqrt(b)*clean+math.sqrt(1-b)*eps
            error=float(np.abs(points[slots]-xy).max())
            assert error<3e-4,(j["id"],error)
            result.append(dict(job=j["id"],slots=slots,scalar_max_absolute_error=error,invalid=r["statistics"]["mode_counts_and_invalid"][-1],tv=r["statistics"]["tv"]))
    summary=dict(completed_jobs=len(result),output_slots=sum(j["sample_count"] for j in jobs),
                 predictions=sum(j["sample_count"]*j["nfe_per_sample"] for j in jobs),jobs=result,
                 scope="Float64 scalar-path comparisons on three fixed slots per job. Counts and TV recomputed for every generated point and the frozen test split. Analytic sampler, no trained network.")
    out.write_bytes((json.dumps(summary,indent=2)+"\n").encode())
    print(summary["completed_jobs"],summary["output_slots"],max(r["scalar_max_absolute_error"] for r in result))



if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,default=HERE/"part16-diffusion-oracle")
    p.add_argument("--out",type=Path,default=HERE/"part16-diffusion-oracle-check.json")
    args=p.parse_args()
    main(args.results,args.out)
