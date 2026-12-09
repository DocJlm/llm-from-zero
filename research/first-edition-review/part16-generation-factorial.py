"""Align four outcomes at each start before comparing step and guidance effects."""
import argparse
from importlib import import_module
from itertools import product
import json
from pathlib import Path
from statistics import fmean, stdev

stats = import_module("part16-generation-statistics")
ORDER = ((16,1),(64,1),(16,3),(64,3))
METRICS = ("nearest_requested","accepted","matched")


def summarize(histogram):
    assert len(histogram)==16
    cells = [0]*4
    contrasts = [0]*5
    for code,count in enumerate(histogram):
        flags = [(code >> i)&1 for i in range(4)]
        for i,flag in enumerate(flags):
            cells[i] += count*flag
        a,b,c,d = flags
        contrasts[(d-c)-(b-a)+2] += count
    a,b,c,d = cells
    delta = (d-c)-(b-a)
    assert sum(n*x for n,x in zip(contrasts,range(-2,3),strict=True))==delta
    return dict(mask_counts=histogram,counts=cells,step_gains=[b-a,d-c],guidance_gains=[c-a,d-b],
                difference_of_step_gains=delta,contrast_histogram=contrasts)


def block(route,train,seed,jobs,table,starts,reference):
    rows=[]
    for n,g in ORDER:
        name=f"S-{route}-{train}-n{n}-s{g}-r{seed}"
        folder,proof,report=stats.job_inputs(jobs[name],starts)
        plan=stats.read(folder/"plan.json")
        assert plan["times"] == [1+i*255//(n-1) for i in reversed(range(n))]+[0]
        rows.append((folder,report,plan))
    for key in ("models","initial_sha256","radius","material_sha256","initial_shape","start_family"):
        assert all(item[2][key]==rows[0][2][key] for item in rows)
    hist={key:[0]*16 for key in METRICS}
    details={}
    for i,cid in enumerate(table):
        sets=[stats.rows_for(folder,report,i,cid) for folder,report,plan in rows]
        assert len({meta["initial_sha256"] for scores,meta in sets})==1
        by_metric={key:[0]*16 for key in METRICS}
        for j,group in enumerate(zip(*(scores for scores,meta in sets),strict=True)):
            mask=dict.fromkeys(METRICS,0)
            for cell,row in enumerate(group):
                assert row["requested"]==cid and row["slot"]==128*i+j and row["completed"]
                nearest=bool(row["nearest"] and not row["tied"] and row["nearest"].split("/")[1]==cid)
                for k,flag in zip(METRICS,(nearest,row["accepted"],row["matched"]),strict=True):
                    if flag:
                        mask[k] |= 1<<cell
            assert mask["matched"] == (mask["nearest_requested"] & mask["accepted"])
            for k,code in mask.items():
                by_metric[k][code]+=1
                hist[k][code]+=1
        for k in METRICS:
            assert sum(by_metric[k])==128
        details[cid]=by_metric
    totals={k:summarize(v) for k,v in hist.items()}
    names=[folder.name for folder,report,plan in rows]
    for k in METRICS:
        assert totals[k]["counts"]==[reference[name][k] for name in names]
        assert sum(totals[k]["mask_counts"])==3072
    return dict(route=route,training_seed=train,sampling_seed=seed,jobs=names,initial_sha256=rows[0][2]["initial_sha256"],
                metrics=totals,by_request=details)


def check_prior(blocks):
    # Old seed-101 tables group the 16 masks into four outcomes separately for each strength.
    prior=stats.read(stats.REC/"sample-steps.json")
    checked=0
    for pair in prior["pairs"]:
        group=blocks[pair["route"],101,pair["sampling_seed"]]
        shift=0 if pair["guidance"]==1 else 2
        assert group["initial_sha256"]==pair["initial_sha256"]
        for cid,old in pair["conditions"].items():
            for k in METRICS:
                current=[0]*4
                for code,count in enumerate(group["by_request"][cid][k]):
                    current[(code>>shift)&3] += count
                key="nearest_condition" if k=="nearest_requested" else k
                expected=old["transitions"][key]
                assert current==[expected[x] for x in ("neither","lost","gained","both")]
                checked+=1
    assert checked==1152
    return checked


def run(summary):
    jobs={j["id"]:j for j in stats.read(stats.LAB/"b-plan-v1.json")["jobs"] if j["group"]=="S"}
    reference=stats.read(summary)["per_job"]
    assert set(reference)==set(jobs) and len(jobs)==96
    table,starts=stats.supports(),{}
    blocks={key:block(*key,jobs,table,starts,reference) for key in product(stats.ROUTES,stats.SEEDS,(11,22))}
    compared=check_prior(blocks)
    across=[]
    for route,seed,k in product(stats.ROUTES,(11,22),METRICS):
        deltas=[blocks[route,t,seed]["metrics"][k]["difference_of_step_gains"] for t in stats.SEEDS]
        across.append(dict(route=route,sampling_seed=seed,metric=k,values=deltas,mean=fmean(deltas),sample_sd=stdev(deltas)))
    return dict(order_steps_scale=ORDER,mask="Bit 0 is 16/1. Bit 3 is 64/3. Within a block each index is one shared start.",
                contrast="(64/3 - 16/3) - (64/1 - 16/1). Histogram bins -2,-1,0,+1,+2.",
                training_seeds=stats.SEEDS,aligned_groups=24*3072,outputs=96*3072,prior_transition_tables_checked=compared,
                summary_sha256=stats.digest(summary),between_training_runs=across,blocks=list(blocks.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary",type=Path,default=stats.REC/"all-repeats/summary.json")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    report=run(args.summary)
    args.out.write_bytes((json.dumps(report,indent=2,allow_nan=False)+"\n").encode())
    print(report["aligned_groups"],"four-way comparisons;",report["prior_transition_tables_checked"],"prior tables")
