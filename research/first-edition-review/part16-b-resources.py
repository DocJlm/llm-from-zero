"""Audit training and generation budgets from verified B receipts. Does not run models."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
DIFF = HERE / "part16-conditional-diffusion"
FROZEN = LAB / "b-plan-v1.json"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def invocation(path, expected_hash, job, status):
    assert digest(path) == expected_hash
    report = read(path)
    assert report["job"] == job["id"] and report.get("status", "complete") == status
    seconds = report.get("seconds_this_invocation",report.get("seconds"))
    peak = report.get("peak_process_bytes")
    assert seconds is None or isfinite(seconds) and seconds>0
    assert peak is None or isinstance(peak,int) and peak>0
    assert report.get("gpu_peak_bytes") is None
    item = dict(path=path.relative_to(ROOT).as_posix(),sha256=expected_hash,status=status,
                recorded_seconds=seconds,peak_process_bytes=peak)
    return report,item


def previous_calls(job, final, final_hash):
    prior = []
    folder = DIFF / "sample-recovery" / job["id"]
    if not folder.is_dir():
        return prior
    proof = read(folder / "resume-check.json")
    assert proof["resumed_report_sha256"] == final_hash and proof["job"] == job["id"]
    report,entry = invocation(folder / "report.json",proof["failed_report_sha256"],job,"failed")
    assert report["plan_sha256"] == final["plan_sha256"] == proof["plan_sha256"]
    assert len(report["shards"])*128 == report["completed"] == proof["verified_prefix_slots"]
    assert all(final["shards"][key] == value for key,value in report["shards"].items())
    assert report["completed"]+proof["additional_images"] == final["completed"]
    entry["prefix_slots"] = report["completed"]
    prior.append(entry)
    return prior


def summarize(inventory):
    checked = read(inventory)
    assert checked["plan_sha256"] == digest(FROZEN)
    plan = {r["id"]:r for r in read(FROZEN)["jobs"]}
    assert len(plan)==len(checked["jobs"])==163
    assert set(plan)=={r["job"] for r in checked["jobs"]}
    totals = Counter()
    groups = {}
    evidence = {}
    for record in checked["jobs"]:
        name = record["job"]
        job = plan[name]
        group = job["group"]
        assert record["group"] == group
        if record["status"] != "recorded_complete":
            continue
        path = ROOT / record["report"]
        report,call = invocation(path,record["report_sha256"],job,"complete")
        metrics = Counter()
        calls = [call]
        if group in ("AT","DT"):
            assert report["started_at_step"] == 0 and report["binding"]["environment"]["device"] == "cpu"
            assert report["completed"] == job["optimizer_updates"]
            training_plan = read(path.parent / "plan.json")
            assert training_plan["job"] == job and training_plan["binding"] == report["binding"]
            assert training_plan["start"]==0 and training_plan["target"]==report["completed"]
            trace = path.parent / "trace.jsonl"
            assert digest(trace)==report["trace_sha256"]
            dropped = 0
            with trace.open("rb") as stream:
                for k,line in enumerate(stream,1):
                    row = json.loads(line)
                    assert row["step"]==k and len(row["indices"])==64
                    if group=="DT":
                        assert 0<=row["dropped"]<=job["batch"]
                        dropped += row["dropped"]
            assert k == report["completed"]
            metrics.update(main_updates=k,training_presentations=k*job["batch"])
            assert metrics["training_presentations"] == job["presentations"]
            if group=="DT":
                audit_path = DIFF / "evaluation" / name.replace("DT-", "DE-") / "recheck.json"
                assert read(audit_path)["condition_drops_in_144000_presentations"] == dropped
                metrics["dropped_conditions"] = dropped
        elif group=="R":
            assert report["passed"] and report["actual_optimizer_updates"] == job["diagnostic_optimizer_updates"]
            metrics["diagnostic_updates"] = report["actual_optimizer_updates"]
        elif group=="X":
            assert report["result"]["rows"] == job["rows"]
            metrics["cache_rows"] = job["rows"]
        elif group=="AR":
            assert record["scored_reconstructions"] == job["reconstructed_slots"]
            metrics["reconstructions"] = record["scored_reconstructions"]
        elif group=="DE":
            check = read(path.parent / "recheck.json")
            assert check["job"] == name
            metrics["predictions"] = check["verified_prediction_images"]
            metrics["errors_including_zero"] = check["verified_per_image_errors_including_zero"]
        elif group in ("S","Z"):
            proof = read(ROOT / record["check"])
            assert proof["report_sha256"]==record["report_sha256"] and proof["job"]==name
            assert report["plan_sha256"] == digest(path.parent / "plan.json")
            inputs = read(path.parent / "plan.json")
            assert inputs["job"]==job and len(inputs["times"])==job["steps"]+1
            calls = previous_calls(job,report,record["report_sha256"])+calls
            slots = sum(v["completed"] for v in report["condition_results"])
            assert slots == proof["slots"] == job["slots"] == report["completed"] and slots%job["batch"]==0
            forwards = slots//job["batch"] * job["steps"]
            evaluations = slots * job["steps"] * (1 if job["cfg_scale"]==1 else 2)
            decoded = slots if job["route"]!="PIX" else 0
            assert forwards == report["completed_forward_calls"] == job["forward_API_calls"]
            assert evaluations == report["completed_branch_example_evals"] == job["branch_example_evals"]
            assert decoded == proof["decoder_images_checked"] == report["completed_decoder_examples"] == job["final_decoder_examples"]
            metrics.update(slots=slots,forward_calls=forwards,branch_examples=evaluations,
                           decoder_examples=decoded,accepted=proof["accepted"],matched=proof["matched"],
                           passed_conditions=proof["passed_conditions"])
        else:
            assert group=="G" and report["optimizer_updates"]==0
        if group in ("AT","DT","S","Z"):
            assert all(c["peak_process_bytes"] and c["recorded_seconds"] for c in calls)
        totals.update(metrics)
        groups.setdefault(group,Counter()).update(metrics)
        evidence[name] = dict(route=job["route"],group=group,counts=dict(metrics),calls=calls)
    assert len(evidence)==checked["recorded_complete"]
    if len(evidence)==163:
        assert totals["main_updates"]==99000 and totals["training_presentations"]==2376000
        assert totals["diagnostic_updates"]==280 and totals["reconstructions"]==8064
        assert totals["cache_rows"]==1944 and totals["predictions"]==147456 and totals["errors_including_zero"]==184320
        assert groups["S"]["slots"]==294912 and groups["Z"]["slots"]==12288
        assert groups["S"]["branch_examples"]==17694720 and groups["Z"]["branch_examples"]==786432
        assert totals["forward_calls"]==393216 and totals["decoder_examples"]==230400
    calls = [c for j in evidence.values() for c in j["calls"]]
    return dict(inventory_sha256=digest(inventory),plan_sha256=digest(FROZEN),recorded_jobs=len(evidence),
                calls_with_time=sum(c["recorded_seconds"] is not None for c in calls),
                calls_with_process_peak=sum(c["peak_process_bytes"] is not None for c in calls),
                max_individual_process_bytes=max(c["peak_process_bytes"] or 0 for c in calls),gpu_peak_bytes=None,
                limits=["Times are per invocation for the measured code sections. Concurrent calls overlap.",
                        "Sampling includes per-condition scoring and writes. Separate decoder time is unavailable.",
                        "Missing measurements are null. Individual Windows peak working sets are not a system peak.",
                        "Sampling work counts are derived from completed slots, steps and branch counts, not hardware counters.",
                        "Counts include only registered work. Recovery prefixes count once. Independent rechecks are excluded."],
                counts=dict(totals),by_group=groups,jobs=evidence)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory",type=Path,default=HERE/"part16-lab109-job-inventory.json")
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    result=summarize(args.inventory)
    args.out.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(result["recorded_jobs"],result["counts"])
