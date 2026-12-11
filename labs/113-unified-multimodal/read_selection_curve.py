"""Recompute the validation table from saved predictions with Python's standard library."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

import data_eval_v1 as data

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def curve(folder):
    config = read(HERE/"b-experiment-v1.json")
    scenes, requests = data.load_data(HERE/config["data"])
    expected = {r["request_id"] for r in requests if r["split"] == "validation"}
    manifest = HERE/config["data"]/"manifest.json"
    verify(digest(manifest) == config["data_manifest_sha256"], "fixed data manifest changed")
    steps = list(range(config["save_every"], config["total_updates"]+1, config["save_every"]))
    rows = []
    seen = Counter()
    condition = None
    for run in sorted(path for path in folder.glob("val-*") if path.is_dir()):
        meta = read(run/"sample.json")
        step = meta["next_step"]
        seen[step] += 1
        current = (meta["profile"], meta["inference_device"], meta["protocol"])
        if condition is None:
            condition = current
        verify(current == condition, f"mixed runs at step {step}")
        verify(meta["split"] == "validation" and meta["complete_request_plan"] and meta["requests_selected"] == len(expected)
               and meta["condition_mode"] == "full" and meta["sample_steps"] == config["sample_steps"]
               and meta["sample_seed"] == config["sample_seed"], f"incomplete or incompatible sampling at step {step}")
        checkpoint = folder/"train"/f"step-{step:06d}.pt"
        verify(digest(checkpoint) == meta["checkpoint_sha256"] == checkpoint.with_suffix(".pt.sha256").read_text().strip(),
               f"checkpoint bytes differ at step {step}")
        verify(digest(run/"predictions.jsonl") == meta["predictions_sha256"] and digest(run/"metrics.json") == meta["metrics_sha256"],
               f"saved output bytes differ at step {step}")
        predictions = data.read_lines(run/"predictions.jsonl")
        verify(len(predictions) == len(expected) and {v["request_id"] for v in predictions} == expected,
               f"validation requests differ at step {step}")
        for prediction in predictions:
            if "raw_file" in prediction:
                path = (run/prediction["raw_file"]).resolve()
                verify(path.is_relative_to((run/"raw").resolve()) and digest(path) == prediction["raw_sha256"],
                       f"raw output bytes differ at step {step}")
        actual = data.evaluate(scenes, requests, predictions, "validation")
        # The published means were produced with compensated floating-point summation.
        # Specify the reduction explicitly so an older interpreter can verify the same rows.
        for task in ("R", "E"):
            errors = [r["mse_RGB"] for r in actual["rows"] if r["task"] == task and "mse_RGB" in r]
            actual["tasks"][task]["mse_mean_given_format"] = fsum(errors)/len(errors) if errors else None
        verify(actual == read(run/"metrics.json"), f"recomputed metrics differ at step {step}")
        tasks = actual["tasks"]
        valid = tasks["R"]
        rates = [tasks[k]["successes"]/tasks[k]["requests"] for k in "QGE"]
        rows.append(dict(step=step, successes={k:tasks[k]["successes"] for k in "QGE"},
                         requests={k:tasks[k]["requests"] for k in "QGRE"}, minimum=min(rates), mean=sum(rates)/3,
                         r_valid=valid["format_valid"], r_scored=valid["mse_count"], r_mse=valid["mse_mean_given_format"]))
    verify(seen == Counter(steps), f"expected one validation result for each of {steps}, received {dict(seen)}")
    rows.sort(key=lambda r:r["step"])
    eligible = all(r["r_valid"] == r["r_scored"] == r["requests"]["R"] == 96 for r in rows)
    chosen = max(rows, key=lambda r:(r["minimum"],r["mean"],-r["r_mse"],-r["step"]))["step"] if eligible else None
    return dict(profile=condition[0], validation_rows=rows, chosen_step=chosen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("observed"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = curve(args.run)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print("步数   Q答对   G成功   E成功   三项最低   三项均值   R有效数   R均方误差")
        for row in result["validation_rows"]:
            fractions = [f"{row['successes'][k]}/{row['requests'][k]}" for k in "QGE"]
            mse = "无" if row["r_mse"] is None else f"{row['r_mse']:.2f}"
            print(f"{row['step']:4d}  "+"  ".join(fractions)+f"    {row['minimum']:.4f}    {row['mean']:.4f}     {row['r_valid']}/96     {mse}")
        print("按事先约定选出的步数", result["chosen_step"] if result["chosen_step"] is not None else "没有合格的完整比较")
