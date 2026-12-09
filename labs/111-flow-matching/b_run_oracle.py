"""Run exactly the selected analytic reference or sampling jobs from the frozen Lab111 B plan."""
import argparse
from pathlib import Path
import numpy as np

import b_integrate as flow
import b_materials as pop
from d_cpu_contract import (LAB, MATERIAL, ENV, INPUTS, SPLITS, Attempt, committed,
                            identity, read, save, sha)


def folder(root,name):
    return root/name.replace("/","--")


def save_array(path,name,data):
    with (path/(name+".npy")).open("xb") as stream:
        np.save(stream,data,allow_pickle=False)


def inputs(job):
    dataset=job["dataset"]
    key="noise" if job["interval"]=="full" else "bridge_start"
    root=MATERIAL/dataset
    batches={}
    for part,count in SPLITS.items():
        stream="sample-"+part
        ids=read(root/(stream+"-ids.json"))["ids"]
        assert ids==[f"{dataset}:{stream}:505:{i:06}" for i in range(count)]
        array=root/(stream+"-"+key+".npy")
        data=np.load(array,allow_pickle=False)
        assert data.dtype==np.float64 and data.shape==(count,2) and np.isfinite(data).all()
        batches[part]=(ids,data,sha(array))
    return batches


def solve(job,run,dist,part,start,n,method,stage):
    mesh=flow.grid(*flow.interval(job["interval"]),n,method)
    f=flow.Field(dist,job["path"],mesh)
    result=np.empty_like(start)
    assert len(start)%job["batch"]==0 and job["batch"]==64
    for i in range(0,len(start),64):
        result[i:i+64]=flow.integrate(f,mesh,start[i:i+64])
        run.event(stage,split=part,first=i,stop=i+64,cumulative_stage_calls=f.calls)
    save_array(run.path,part+"-"+stage,result)
    run.result["analytic_calls"]+=f.calls
    run.result["analytic_samples"]+=f.samples
    return result


def reference(job,run,dist,part,start):
    coarse=solve(job,run,dist,part,start,job["coarse_steps"],job["method"],"coarse")
    fine=solve(job,run,dist,part,start,job["fine_steps"],job["method"],"fine")
    finite=np.isfinite(fine).all(axis=1)&np.isfinite(coarse).all(axis=1)
    abs_diff,relative=flow.error(coarse,fine)
    save_array(run.path,part+"-coarse-fine",np.stack([abs_diff,relative],axis=1))
    passed=bool(finite.all() and np.all(relative<=job["convergence_threshold"]))
    output=dict(coarse_vs_fine=flow.stats(relative),exact=None,finite=int(finite.sum()),
                failed_slots=np.flatnonzero(~finite|(relative>job["convergence_threshold"])).tolist())
    if job["exact_gaussian_reference"]:
        exact=flow.exact_g(dist,job["path"],*flow.interval(job["interval"]),start)
        save_array(run.path,part+"-exact",exact)
        diff,exact_error=flow.error(fine,exact)
        save_array(run.path,part+"-fine-exact",np.stack([diff,exact_error],axis=1))
        output["exact"]=flow.stats(exact_error)
        passed=passed and bool(np.isfinite(exact_error).all() and np.all(exact_error<=job["exact_error_threshold"]))
    output["passed"]=passed
    return output


def evaluate(job,run,dist,part,start,root):
    import b_metrics
    rid,=job["dependencies"]
    parent=folder(root,rid)
    refjob=read(parent/"plan.json")
    assert all(refjob[key]==job[key] for key in ("dataset","path","interval","batch","source_count"))
    assert read(parent/"result.json")["splits"][part]["passed"]
    assert read(parent/"slots.json")[part]==read(run.path/"slots.json")[part]
    target=np.load(parent/(part+"-fine.npy"),allow_pickle=False)
    result=solve(job,run,dist,part,start,job["steps"],job["method"],"points")
    mask=np.isfinite(result).all(axis=1)
    save_array(run.path,part+"-finite",mask)
    absolute,relative=flow.error(result,target)
    save_array(run.path,part+"-solver",np.stack([absolute,relative],axis=1))
    independent=b_metrics.target_sample(dist,part,job["interval"])
    save_array(run.path,part+"-independent",independent)
    metrics=b_metrics.measure(dist,job["path"],job["interval"],result,independent)
    run.event("metrics",split=part)
    return dict(fine_reference=rid,absolute=flow.stats(absolute), relative=flow.stats(relative),
                population=metrics,passed=bool(mask.all() and metrics["status"]=="complete"))


def run_job(job,opts,gates,base):
    name=job["id"]
    is_reference=job["kind"]=="oracle_reference"
    deps={"B:"+n:committed(folder(opts.out,n),n) for n in job["dependencies"]}
    deps.update(gates)
    binding=read(LAB/"d-bindings-v1.json")["combined_dependencies"]["B:"+name]
    assert set(binding)==set(deps)
    for n in job["dependencies"]:
        assert read(folder(opts.out,n)/"identity.json")["base"]==base
    iden=dict(base=base,dependencies=deps)
    if not is_reference:
        iden["metrics_sha256"]=sha(LAB/"b_metrics.py")
    with Attempt(folder(opts.out,name),job,iden,16*2**20) as run:
        run.event("before_loading_inputs")
        dist,=[d for d in read(LAB/"b-inputs-v1.json")["distributions"] if d["id"]==job["dataset"]]
        batches=inputs(job)
        assert sum(len(x) for ids,x,h in batches.values())==job["source_count"]
        run.result.update(splits={},analytic_calls=0,analytic_samples=0,
                          exposed_inputs=["position","time"],dtype="float64",model_weights=None)
        save(run.path/"slots.json",{part:dict(ids=ids,source_sha256=h) for part,(ids,x,h) in batches.items()})
        for part,(_,data,_) in batches.items():
            if is_reference:
                proof=reference(job,run,dist,part,data)
            else:
                proof=evaluate(job,run,dist,part,data,opts.out)
            run.result["splits"][part]=proof
        assert run.result["analytic_calls"]==job["planned_analytic_calls"]
        assert run.result["analytic_samples"]==job["planned_analytic_samples"]
        assert run.result["network_calls"]==job["planned_network_calls"]==0
        assert all(row["passed"] for row in run.result["splits"].values()),"Convergence or completeness gate failed"
        run.event("all_splits")
    committed(run.path,name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-wheels",type=Path,required=True)
    parser.add_argument("--wheels",type=Path,required=True)
    parser.add_argument("--gates",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--kind",choices=["oracle_reference","oracle_sample_evaluate"],required=True)
    parser.add_argument("--dataset",choices=["G","M8"])
    parser.add_argument("--job",action="append")
    opts=parser.parse_args()
    jobs=[r for r in read(LAB/"b-plan-v1.json")["jobs"] if r["kind"]==opts.kind
          and (not opts.dataset or r["dataset"]==opts.dataset) and (not opts.job or r["id"] in opts.job)]
    if not jobs or opts.job and len(jobs)!=len(opts.job):
        parser.error("No matching frozen job or duplicate job")
    if any(folder(opts.out,j["id"]).exists() for j in jobs):
        raise FileExistsError("Existing attempts must be preserved. Select new jobs or a new output directory.")
    info=identity(opts.shared_wheels,opts.wheels)
    gates={}
    for name,slug in ((ENV,"environment"),(INPUTS,"inputs")):
        path=opts.gates/slug
        gates[name]=committed(path,name)
        record=read(path/"identity.json")
        assert record["cpu"]==info
        if name==INPUTS:
            assert record["dependencies"]=={ENV:gates[ENV]}
    sources={n:sha(LAB/n) for n in ("b_run_oracle.py","b_integrate.py")}
    failed=[]
    for j in jobs:
        try:
            run_job(j,opts,gates,dict(cpu=info,sources=sources))
        except AssertionError as error:
            if str(error)!="Convergence or completeness gate failed":
                raise
            failed.append(j["id"])
    if failed:
        raise RuntimeError("Retained failures: "+str(failed))


if __name__=="__main__":
    main()
