"""Join the frozen B plan to actual report files without modifying the registered jobs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIRST = HERE / "part16-first-stage"
DIFF = HERE / "part16-conditional-diffusion"
PLAN = ROOT / "labs/109-latent-image-generation/b-plan-v1.json"
SPLITS = {"train":216, "dev":72, "combination_holdout":96}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def directory(job):
    group = job["group"]
    if group == "R":
        return (DIFF if job["id"].endswith("-diff") else FIRST) / "recovery"
    return {"G":HERE / "part16-latent-gates", "AT":FIRST / "train", "AR":FIRST / "evaluation",
            "X":FIRST / "evaluation", "DT":DIFF / "train", "DE":DIFF / "evaluation",
            "S":DIFF / "samples", "Z":DIFF / "samples"}[group]


def evidence(job):
    name, group = job["id"], job["group"]
    folder = directory(job) / name
    path = folder / "report.json"
    row = dict(job=name, group=group, depends_on=job["depends_on"], status="no_report")
    if not path.is_file():
        return row
    r = read(path)
    assert r["job"] == name
    row.update(report=path.relative_to(ROOT).as_posix(), report_sha256=digest(path))
    if r.get("status", "complete") != "complete":
        row.update(status=r["status"], completed=r["completed"])
        return row
    if group == "G":
        assert r["passed"] and r["identical_reload"] and digest(folder / "model.pt") == r["checkpoint_sha256"]
    elif group == "R":
        assert r["passed"] and r["matched_steps"] == 20
        row["diagnostic_updates"] = r["actual_optimizer_updates"]
    elif group in ("AT", "DT"):
        assert r["completed"] == job["optimizer_updates"] and r["seed"] == job["seed"]
        assert digest(folder / "trace.jsonl") == r["trace_sha256"]
        assert all(digest(folder / n) == h for n,h in r["checkpoints"].items())
        row["training_updates"] = r["completed"]
    elif group in ("AR", "X"):
        checkpoint = FIRST / "train" / f"AT-{job['route']}-{job['seed']}" / "step-3000.pt"
        assert digest(checkpoint) == r["checkpoint_sha256"]
        result = r["result"]
        if group == "X":
            assert result["rows"] == 216 and digest(folder / "latents.npz") == result["arrays_sha256"]
            row.update(cache_rows=result["rows"], terminal_passed=result["terminal_passed"])
        else:
            for split, count in SPLITS.items():
                for view, item in result[split].items():
                    assert item["rows"] == count and digest(folder / f"{split}-{view}.npz") == item["arrays_sha256"]
            row["scored_reconstructions"] = sum(v["rows"] for views in result.values() for v in views.values())
            row["quality_by_split_and_view"] = {split: {view:v["thresholds"] for view,v in views.items()} for split,views in result.items()}
    elif group == "DE":
        checkpoint = DIFF / "train" / f"DT-{job['route']}-{job['seed']}" / "step-6000.pt"
        assert digest(checkpoint) == r["checkpoint_sha256"]
        assert all(len(r["results"][split]["ids"]) == count and len(r["results"][split]["by_time"]) == 8 for split,count in SPLITS.items())
        row["dev_ema_given_below_zero"] = r["dev_ema_given_below_zero"]
    else:
        check = DIFF / "sample-checks" / (name + ".json")
        if not check.is_file():
            row["status"] = "awaiting_sample_check"
            return row
        proof = read(check)
        assert proof["report_sha256"] == row["report_sha256"] and proof["slots"] == r["completed"] == job["slots"]
        assert proof["first_batch_replayed_steps"] == job["steps"] and proof["midpoint_reloaded"]
        row.update(scored_slots=proof["slots"], passed_conditions=proof["passed_conditions"], check=check.relative_to(ROOT).as_posix())
    row["status"] = "recorded_complete"
    return row


def main():
    jobs = [evidence(j) for j in read(PLAN)["jobs"]]
    assert len(jobs) == len({j["job"] for j in jobs}) == 163
    complete = {j["job"] for j in jobs if j["status"] == "recorded_complete"}
    assert all(set(j["depends_on"]) <= complete for j in jobs if j["job"] in complete)
    groups = {g:dict(Counter(j["status"] for j in jobs if j["group"] == g)) for g in sorted({j["group"] for j in jobs})}
    result = dict(plan_sha256=digest(PLAN), planned=163, recorded_complete=len(complete), groups=groups, jobs=jobs,
                  scope="Report inventory for registered Lab109 B jobs. Output quality and diagnostic gates have their own fields.")
    (HERE / "part16-lab109-job-inventory.json").write_bytes((json.dumps(result, indent=2)+"\n").encode())
    print(len(complete), groups)


if __name__ == "__main__":
    main()
