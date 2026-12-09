"""Compare the same initial slots at 16 and 64 DDIM steps using only the standard library."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORD = HERE / "part16-conditional-diffusion"
METRICS = ("nearest_condition", "accepted", "matched")
STATES = ("neither", "gained", "lost", "both")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_job(record, route, scale, seed, steps):
    name = f"S-{route}-101-n{steps}-s{scale}-r{seed}"
    folder = record / "samples" / name
    plan = read(folder / "plan.json")
    report = read(folder / "report.json")
    proof = read(record / "sample-checks" / (name + ".json"))
    job = plan["job"]
    assert (job["id"], job["seed"], job["sampling_seed"], job["cfg_scale"], job["steps"]) == (name, 101, seed, scale, steps)
    assert job["route"] == route and job["group"] == "S"
    assert plan["times"] == [1 + i * 255 // (steps - 1) for i in reversed(range(steps))] + [0]
    assert report["job"] == proof["job"] == name and report["status"] == "complete"
    assert report["plan_sha256"] == digest(folder / "plan.json")
    assert proof["report_sha256"] == digest(folder / "report.json")
    assert proof["slots"] == report["planned"] == report["completed"] == 3072
    assert proof["midpoint_reloaded"] and proof["first_batch_replayed_steps"] == steps
    assert report["completed_forward_calls"] == job["forward_API_calls"] == steps * 96
    assert report["completed_branch_example_evals"] == job["branch_example_evals"] == steps * 3072 * (1 if scale == 1 else 2)
    return folder, plan, report, proof


def slot_metrics(row):
    nearest = row["nearest"]
    nearest_condition = bool(nearest and not row["tied"] and nearest.split("/")[1] == row["requested"])
    assert row["matched"] == (row["accepted"] and nearest_condition)
    return nearest_condition, row["accepted"], row["matched"]


def condition_rows(folder, report, index, cid):
    shard = folder / cid
    receipt = read(shard / "receipt.json")
    assert digest(shard / "receipt.json") == report["shards"][cid]["receipt_sha256"]
    assert digest(shard / "slots.jsonl") == receipt["files"]["slots.jsonl"]
    assert (receipt["condition"], receipt["requested"]) == (index, cid)
    rows = [json.loads(line) for line in (shard / "slots.jsonl").read_bytes().splitlines()]
    assert [row["slot"] for row in rows] == list(range(index * 128, (index + 1) * 128))
    assert all(row["requested"] == cid and row["completed"] for row in rows)
    return receipt["initial_sha256"], rows


def pool(tables):
    return {metric: {state: sum(t[metric][state] for t in tables) for state in STATES} for metric in METRICS}


def compare(record, route, scale, seed):
    short, long = [load_job(record, route, scale, seed, steps) for steps in (16, 64)]
    for key in ("initial_sha256", "initial_shape", "start_family", "models", "material_sha256", "radius"):
        assert short[1][key] == long[1][key], (route, scale, seed, key)
    conditions = {}
    shifted_joint_hits = 0
    for i in range(24):
        cid = f"c{i // 8}s{i // 4 % 2}p{i % 4}"
        first_hash, earlier = condition_rows(short[0], short[2], i, cid)
        last_hash, later = condition_rows(long[0], long[2], i, cid)
        assert first_hash == last_hash
        left, right = [job[2]["condition_results"][i] for job in (short, long)]
        assert left["condition"] == right["condition"] == cid
        assert left["support"] == right["support"] and left["split"] == right["split"]
        counts = {metric: dict.fromkeys(STATES, 0) for metric in METRICS}
        for a, b in zip(earlier, later, strict=True):
            for metric, was, now in zip(METRICS, slot_metrics(a), slot_metrics(b), strict=True):
                counts[metric][STATES[2 * int(was) + int(now)]] += 1
        # A deliberately wrong alignment. Rotate inside the same request to preserve both marginals.
        shifted_joint_hits += sum(a["matched"] and later[(j+1) % len(later)]["matched"] for j,a in enumerate(earlier))
        for metric in ("matched", "accepted"):
            t = counts[metric]
            assert t["lost"] + t["both"] == left[metric] and t["gained"] + t["both"] == right[metric]
        conditions[cid] = dict(split=left["split"], transitions=counts, target_modes=len(left["support"]),
                               coverage=[left["coverage"], right["coverage"]], tv=[left["tv"], right["tv"]])
    totals = pool([c["transitions"] for c in conditions.values()])
    split_totals = {s: pool([c["transitions"] for c in conditions.values() if c["split"] == s]) for s in ("seen", "holdout")}
    for metric in METRICS:
        assert sum(totals[metric].values()) == 3072
        assert sum(split_totals["seen"][metric].values()) == 2304
        assert sum(split_totals["holdout"][metric].values()) == 768
    m = totals["matched"]
    shifted_lost = m["both"] + m["lost"] - shifted_joint_hits
    shifted_gained = m["both"] + m["gained"] - shifted_joint_hits
    control = dict(neither=3072-shifted_lost-shifted_gained-shifted_joint_hits, gained=shifted_gained,
                   lost=shifted_lost, both=shifted_joint_hits)
    return dict(route=route, guidance=scale, sampling_seed=seed, initial_sha256=short[1]["initial_sha256"],
                jobs=[case[0].name for case in (short, long)], forward_calls=[case[2]["completed_forward_calls"] for case in (short, long)],
                branch_examples=[case[2]["completed_branch_example_evals"] for case in (short, long)],
                passed_conditions=[case[3]["passed_conditions"] for case in (short, long)],
                transitions=totals, split_totals=split_totals, conditions=conditions,
                deliberately_shifted_match_control=control)


def study(record):
    pairs = [compare(record, route, scale, seed)
             for route in ("PIX", "AE", "KL", "VQ") for scale in (1, 3) for seed in (11, 22)]
    interactions = []
    for route in ("PIX", "AE", "KL", "VQ"):
        for seed in (11, 22):
            weak, strong = [p for p in pairs if p["route"] == route and p["sampling_seed"] == seed]
            assert (weak["guidance"], strong["guidance"]) == (1, 3) and weak["initial_sha256"] == strong["initial_sha256"]
            effects = {}
            for metric in METRICS:
                cells = []
                for case in (weak, strong):
                    t = case["transitions"][metric]
                    cells.extend((t["lost"] + t["both"], t["gained"] + t["both"]))
                a, b, c, d = cells
                effects[metric] = dict(counts=cells, step_gain_at_scale_1=b-a, step_gain_at_scale_3=d-c,
                                       difference_of_step_gains=(d-c)-(b-a))
            interactions.append(dict(route=route, sampling_seed=seed, denominator_per_cell=3072, metrics=effects))
    return dict(training_seed=101, steps=[16, 64], pairs=pairs, factorial_cell_order=["16/s1","64/s1","16/s3","64/s3"],
                factorial=interactions, jobs=32, output_slots=98304,
                paired_slots=49152, conditions_per_job=24, slots_per_condition=128)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=RECORD)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = study(args.record)
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["jobs"], "jobs;", result["paired_slots"], "paired slots")
