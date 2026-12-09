"""Recount registered generation slots. Never pool mode histograms across requests."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import product
import json
from math import isclose
from pathlib import Path
from statistics import fmean, stdev

HERE = Path(__file__).resolve().parent
REC = HERE / "part16-conditional-diffusion"
LAB = HERE.parents[1] / "labs/109-latent-image-generation"
MATERIAL = LAB / "results/materials-first-v1"
ROUTES = ("PIX","AE","KL","VQ")
SEEDS = (101,202,303)
COUNTS = ("planned","completed","finite","bounded","nearest_requested","accepted","matched","passed_conditions")
MODES = ("coverage","legal_coverage","other","tv")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(row) for row in path.read_bytes().splitlines()]


def supports():
    refs = lines(MATERIAL / "evaluation-library.jsonl")
    table = {}
    for i in range(24):
        cid = f"c{i//8}s{i//4%2}p{i%4}"
        rows = refs[i*16:(i+1)*16]
        assert all(r["condition_id"] == cid for r in rows)
        assert [r["variant"] for r in rows] == list(range(16))
        split = "holdout" if all(r["split"]=="combination_holdout" for r in rows) else "seen"
        support = [r["variant"] for r in rows if r["split"] in ("train","combination_holdout")]
        assert len(support) == (12 if split=="seen" else 16)
        table[cid] = (split,support)
    assert len(refs)==384 and sum(s=="holdout" for s,v in table.values())==6
    return table


def job_inputs(job, starts):
    name = job["id"]
    folder = REC / "samples" / name
    proof = read(REC / "sample-checks" / (name+".json"))
    report = read(folder / "report.json")
    plan = read(folder / "plan.json")
    assert proof["job"] == report["job"] == name and plan["job"] == job
    assert proof["report_sha256"] == digest(folder / "report.json")
    assert report["plan_sha256"] == digest(folder / "plan.json")
    assert report["status"] == "complete" and not report["unfinished_slots"] and report["error"] is None
    assert proof["slots"] == job["slots"] == report["planned"] == report["completed"] == 3072
    assert proof["midpoint_reloaded"] and proof["first_batch_replayed_steps"] == job["steps"]
    assert proof["decoder_images_checked"] == job["final_decoder_examples"]
    assert report["completed_branch_example_evals"] == job["branch_example_evals"]
    assert report["completed_forward_calls"] == job["forward_API_calls"]
    assert report["completed_decoder_examples"] == job["final_decoder_examples"]
    train = read(REC / "train" / job["depends_on"][0] / "report.json")
    model = plan["models"]
    final = job["group"] == "S"
    assert model["training_binding"] == train["binding"]
    assert model["denoiser_weights"] == ("ema" if final else "raw")
    assert model["denoiser_sha256"] == train["checkpoints"]["step-6000.pt" if final else "step-0000.pt"]
    assert plan["material_sha256"] == digest(MATERIAL / "report.json")
    assert plan["radius"] == read(MATERIAL / "scorer-contract.json")["acceptance_radius"]
    family = "PIX" if job["route"] == "PIX" else "LAT"
    assert plan["start_family"] == family
    if family == "LAT":
        inputs = train["binding"]["inputs"]
        assert model["first_stage_sha256"] == inputs["weights_sha256"]
        assert model["cache_receipt"] == inputs["export_sha256"]
    key = f'{family}-{job["sampling_seed"]}'
    assert starts.setdefault(key,plan["initial_sha256"]) == plan["initial_sha256"]
    assert len(set(starts.values())) == len(starts)
    return folder,proof,report


def rows_for(folder, report, i, cid):
    receipt = folder / cid / "receipt.json"
    assert digest(receipt) == report["shards"][cid]["receipt_sha256"]
    meta = read(receipt)
    assert meta["condition"] == i and meta["requested"] == cid
    path = folder / cid / "slots.jsonl"
    assert digest(path) == meta["files"]["slots.jsonl"]
    rows = lines(path)
    assert len(rows)==128 and all(r["requested"]==cid and r["slot"]==128*i+k for k,r in enumerate(rows))
    return rows,meta


def recount(job, starts, table, limits):
    folder,proof,report = job_inputs(job,starts)
    assert list(report["shards"]) == list(table)
    result = {}
    for i,((cid,(split,support)),orig) in enumerate(zip(table.items(),report["condition_results"],strict=True)):
        assert (orig["condition"],orig["split"],orig["support"]) == (cid,split,support)
        rows,_ = rows_for(folder,report,i,cid)
        values = {k:sum(r[k] for r in rows) for k in ("completed","finite","bounded","accepted","matched")}
        assert all(orig[k]==v for k,v in values.items())
        assert values["completed"]==128 and orig["planned"]==128
        nearest = 0
        for row in rows:
            same = bool(row["nearest"] and not row["tied"] and row["nearest"].split("/")[1]==cid)
            nearest += same
            assert row["matched"] == (row["accepted"] and same)
        counts = Counter(r["variant"] for r in rows if r["matched"])
        bins = [counts[v] for v in support]
        assert bins==orig["counts"] and 128-sum(bins)==orig["other"]
        # TV = 1 - overlap with the target, including zero overlap for the extra class.
        tv = 1-sum(min(1/len(support),n/128) for n in bins)
        assert isclose(tv,orig["tv"],abs_tol=1e-14)
        coverage = sum(n>0 for n in bins)
        assert coverage==orig["coverage"] and len(counts)==orig["legal_coverage"]
        passed = (values["matched"]/128>=limits[split+"_success"] and coverage>=limits[split+"_coverage"]
                  and tv<=limits[split+"_tv"])
        assert passed == orig["passed"]
        result[cid] = dict(planned=128,nearest_requested=nearest,**values,passed_conditions=int(passed),
                           coverage=coverage,legal_coverage=len(counts),other=128-sum(bins),tv=tv)
    for scope in ("all","seen","holdout"):
        ids = [cid for cid,(split,_) in table.items() if scope in ("all",split)]
        result[scope] = {k:sum(result[cid][k] for cid in ids) for k in COUNTS}
    for k in ("matched","accepted","passed_conditions"):
        assert result["all"][k] == proof[k]
    assert report["passed_all_conditions"] == (result["all"]["passed_conditions"]==24)
    return result,proof["report_sha256"]


def write_tables(routes, dest):
    assert len(set(routes)) == len(routes)
    table,starts,scores,checks = supports(),{},{},{}
    limits = read(LAB / "b-design-v1.json")["evaluation"]["quality_thresholds"]
    jobs = [j for j in read(LAB / "b-plan-v1.json")["jobs"] if j["route"] in routes and j["group"]=="S"]
    assert len(jobs)==24*len(routes)
    for job in jobs:
        name = job["id"]
        scores[name],checks[name] = recount(job,starts,table,limits)
    dest.mkdir(exist_ok=True,parents=True)
    csv_path = dest / "by-condition.csv"
    with csv_path.open("w",newline="",encoding="utf-8") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(("route","steps","cfg_scale","scope","split","measure","sampling_seed",
                         "train_101","train_202","train_303","mean","sample_sd"))
        for route,n,g in product(routes,(16,64),(1,3)):
            runs = [[scores[f"S-{route}-{s}-n{n}-s{g}-r{r}"] for s in SEEDS] for r in (11,22)]
            for scope in ("all","seen","holdout",*table):
                split = table[scope][0] if scope in table else scope
                for k in COUNTS + (MODES if scope in table else ()):
                    a,b = [[run[scope][k] for run in group] for group in runs]
                    for seed,values in (("11",a),("22",b),("22_minus_11",[y-x for x,y in zip(a,b,strict=True)])):
                        writer.writerow((route,n,g,scope,split,k,seed,*values,fmean(values),stdev(values)))
    counts = {job:run["all"] for job,run in scores.items()}
    totals = {k:sum(row[k] for row in counts.values()) for k in COUNTS}
    assert totals["planned"] == totals["completed"] == len(routes)*24*3072
    summary = dict(routes=routes, training_seeds=SEEDS, sampling_seeds=[11,22], paired="22 minus 11 within each training run",
                   units="Counts per job, split or condition. Mode metrics for individual requests only. SD denominator = 2.",
                   starts=starts, condition_support=table, totals=totals, per_job=counts, report_sha256=checks,
                   table_sha256=digest(csv_path))
    (dest / "summary.json").write_bytes((json.dumps(summary,indent=2,allow_nan=False)+"\n").encode())
    print(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--routes", nargs="+", choices=ROUTES, default=ROUTES)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    write_tables(args.routes,args.out)
