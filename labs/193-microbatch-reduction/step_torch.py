"""One CPU process for real SGD/AdamW updates, two for the unchanged Lab193 gradient pipeline."""
import argparse
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

from step_math import HERE, PLAN, check_record, digest, flat, load, unpack


def save(path, obj):
    with path.open("xb") as stream:
        stream.write((json.dumps(obj,indent=2,allow_nan=False,ensure_ascii=False)+"\n").encode())


def pipeline(net,spec,folder):
    # Keep all original relative file names but test a different second mask in a private copy.
    with TemporaryDirectory() as temp:
        temp=Path(temp)
        for name in ("run_pipeline.py","inspect_run.py"):
            copyfile(HERE/name,temp/name)
        net=dict(net,masks={"all":net["masks"]["all"],"cross":unpack(spec["masks"]["cross"])})
        save(temp/"plan.json",net)
        out=temp/"pipeline.json"
        subprocess.run([sys.executable,"-B","-X","utf8","run_pipeline.py","--save",str(out)],cwd=temp,check=True)
        result=json.loads(out.read_bytes())
        assert result["plan_sha256"]==digest(temp/"plan.json")
        assert result["optimizer_steps"]==0 and result["processes"]==2
        assert len(result["runs"])==12
        copyfile(temp/"plan.json",folder/"cross_plan.json")
        copyfile(out,folder/"pipeline.json")


def measure(net,spec,folder):
    import torch
    from torch.nn import functional as F
    torch.set_num_threads(1)
    dtype=torch.float64
    x=torch.tensor(net["inputs"],dtype=dtype)
    y=torch.tensor(net["labels"])
    def trajectory(method,seq,rule):
        w,v=[torch.tensor(net[key],dtype=dtype,requires_grad=True) for key in ("first_weight","second_weight")]
        params=[w,v]
        def weights():
            return flat([p.detach().tolist() for p in params])
        cls={"adamw":torch.optim.AdamW,"sgd":torch.optim.SGD}[method]
        opt=cls(params,foreach=False,fused=False,**spec["optimizers"][method])
        def reductions(mask):
            logits=torch.tanh(x@w)@v
            terms=F.cross_entropy(logits.reshape(-1,2),y.reshape(-1),reduction="none").reshape(4,2)
            groups=torch.stack([row[use].mean() for row,use in zip(terms,mask) if use.any()])
            return dict(positions=terms[mask].mean(),batches=groups.mean(),four=4*groups.mean(),sum=groups.sum())
        records=[]
        for i,name in enumerate(seq,1):
            mask=torch.tensor(unpack(spec["masks"][name]),dtype=torch.bool)
            opt.zero_grad(set_to_none=True)
            loss=reductions(mask)[rule]
            loss.backward()
            row=dict(mask=name,before=weights(),objective=loss.item(),grad=flat([p.grad.tolist() for p in params]))
            opt.step()
            if method=="adamw":
                assert all(opt.state[p]["step"].item()==i for p in params)
                row["m"]=flat([opt.state[p]["exp_avg"].tolist() for p in params])
                row["v"]=flat([opt.state[p]["exp_avg_sq"].tolist() for p in params])
            with torch.no_grad():
                updated=reductions(mask)
            row.update(after=weights(),means_after=[updated[k].item() for k in ("positions","batches")])
            records.append(row)
        return records
    traces={"/".join([method,*seq,rule]):trajectory(method,seq,rule)
            for method in spec["optimizers"] for seq in spec["sequences"] for rule in spec["objectives"]}
    out=folder/"updates.json"
    save(out,dict(step_plan=digest(PLAN),torch=str(torch.__version__),threads=torch.get_num_threads(),
                  dtype=str(dtype),device=str(x.device),runs=traces))
    print(check_record(net,spec,out))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="A new local folder")
    args=parser.parse_args()
    target=args.output.resolve()
    if target.exists():
        parser.error("Output already exists")
    net,spec=load()
    with TemporaryDirectory(dir=target.parent) as tmp:
        staging=Path(tmp)/"results"
        staging.mkdir()
        pipeline(net,spec,staging)
        measure(net,spec,staging)
        staging.rename(target)
