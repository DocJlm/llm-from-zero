"""Recount D05 CPU windows using only Python's standard library. No model loading or training."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median


LAB = Path(__file__).resolve().parent
BASE = LAB.parents[1] / "research/first-edition-review/part16-lab110"
SUMMARY = BASE / "d05-summary"
MICRO = {"B-cpu-full": 24, "B-cpu-accum": 2}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def window(folder, repeat, micro):
    root = folder / f"repeat-{repeat}"
    times = read(root / "timings.json")
    memory = read(root / "resources.json")
    steps = [json.loads(line) for line in (root / "rank0.jsonl").read_bytes().splitlines()]
    assert times["repeat"] == repeat and len(steps) == 60
    for number, row in enumerate(steps, 1):
        assert row["step"] == row["updates"] == number and row["optimizer_updated"]
        assert row["valid"] == len(row["per_sample_hex"]) == len(row["batch"]["ids"]) == 24
        assert row["micro"] == micro and row["input_ns"] > 0 and row["training_ns"] > 0
        assert row["transfer_ns"] is None and not row["missing"]
    for name, chunk in (("warmup", steps[:10]), ("measured", steps[10:])):
        record = times[name]
        count = sum(row["valid"] for row in chunk)
        assert record["updates"] == len(chunk) and record["presentations"] == count
        for field in ("input_ns", "training_ns"):
            assert record[field] == sum(row[field] for row in chunk)
        assert record["wall_ns"] >= record["input_ns"] + record["training_ns"]
        assert count * 1e9 / record["wall_ns"] == record["samples_per_second"]
    measured = times["measured"]
    samples = memory["samples"]
    assert [s["stage"] for s in samples] == [
        "after_imports_and_dependencies", "initial_model",
        *(f"step-{n}" for n in range(1, 61)), "validation", "commit"]
    for point in samples:
        assert point["sampled_sum_bytes"] == sum(
            v for k, v in point.items() if k.endswith("_working_set_bytes"))
    peak = max(s["process_peak_bytes"] for s in samples)
    steady = max(s["rank0_working_set_bytes"] for s in samples[12:62])
    combined = max(s["sampled_sum_bytes"] for s in samples)
    assert (peak, steady, combined) == (memory["process_peak_bytes"], memory["steady_sample_peak_bytes"],
                                        memory["sampled_combined_peak_bytes"])
    return dict(repeat=repeat, seconds=measured["wall_ns"]/1e9, samples_per_second=measured["samples_per_second"],
                rank_peak_bytes=peak, measured_sample_peak_bytes=steady, combined_sample_peak_bytes=combined,
                save_seconds=times["commit_ns"]/1e9, validation_seconds=times["validation_ns"]/1e9)


def profile(job, budget, audit):
    path = BASE / "d05-v2" / job["id"]
    manifest = read(path / "manifest.json")
    assert digest(path / "manifest.json") == audit["manifest_sha256"]
    # The small download excludes checkpoints and the host-specific identity.
    names = ["plan.json", "result.json", "resources.json"]
    names += [f"repeat-{n}/{f}" for n in (1, 2, 3) for f in ("timings.json", "resources.json", "rank0.jsonl")]
    for name in names:
        item = manifest[name]
        assert (path/name).stat().st_size == item["bytes"] and digest(path/name) == item["sha256"], name
    plan = read(path / "plan.json")
    result = read(path / "result.json")
    assert plan["job"] == job and plan["lower_bounds"] == budget
    assert result["job"] == job["id"] and result["status"] == "completed"
    assert result["actual_updates"] == job["optimizer_updates"] == 180 and result["measured_presentations"] == 3600
    size = (16 if job["model"] == "AE" else 20) * budget["trainable_parameters"] + 8 * budget["fixed_values"]
    assert size == budget["training_state_tensor_lower_bytes"]
    micro = MICRO[job["environment"]]
    windows = [window(path, n, micro) for n in (1, 2, 3)]
    speeds = [r["samples_per_second"] for r in windows]
    assert speeds == result["throughputs"] and median(speeds) == result["median_samples_per_second"]
    assert windows == audit["repeats"] and median(speeds) == audit["median_samples_per_second"]
    return dict(model=job["model"], microbatch=micro, accumulation=24//micro, lower_bytes=size,
                median_samples_per_second=median(speeds), max_sampled_step_bytes=max(
                    r["measured_sample_peak_bytes"] for r in windows), windows=windows)


def recount():
    report = read(SUMMARY / "audit.json")
    jobs = [j for j in read(LAB / "d-plan-v1.json")["jobs"] if j["group"] == "D05" and j["environment"] in MICRO]
    budgets = {b["model"]: b for b in read(LAB / "d-resources-v1.json")["B_states"]}
    assert len(jobs) == len(report["jobs"]) == 32 and len(budgets) == 16
    assert {(j["model"], j["environment"]) for j in jobs} == {(m, e) for m in budgets for e in MICRO}
    result = {}
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    for job in jobs:
        name = job["id"]
        rows = profile(job, budgets[job["model"]], report["jobs"][name])
        if not result:
            writer.writerow(["job", *rows["windows"][0]])
        for window_row in rows["windows"]:
            writer.writerow([name, *window_row.values()])
        result[name] = rows
    csv_bytes = table.getvalue().encode()
    assert csv_bytes == (SUMMARY / "windows.csv").read_bytes()
    assert sha256(csv_bytes).hexdigest() == report["table_sha256"]
    return result, csv_bytes


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="D64-L4-P2")
    parser.add_argument("--csv", type=Path, help="Write the 96 recounted rows to a new file")
    args = parser.parse_args()
    all_rows, data = recount()
    chosen = [r for r in all_rows.values() if r["model"] == args.model]
    if len(chosen) != 2:
        parser.error("Choose a model from " + ", ".join(sorted({r["model"] for r in all_rows.values()})))
    if args.csv:
        with args.csv.open("xb") as out:
            out.write(data)
    print(json.dumps(dict(verified_windows=len(all_rows)*3, measured_presentations=len(all_rows)*3600,
                          new_updates=0, profiles=chosen), indent=2))
