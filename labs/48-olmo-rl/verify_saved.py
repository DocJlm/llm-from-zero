"""Independent saved-output arithmetic and source identity; standard library only."""
from pathlib import Path
import argparse
import hashlib
import json
import math
from oracle import scalar, queue_oracle

BASE = Path(__file__).resolve().parent
DEFAULT = BASE / "runs/2026-09-20-cpu-v1/report.json"


def close(x, y, tolerance=3e-14):
    if isinstance(x, list):
        assert isinstance(y, list) and len(x) == len(y)
        for a,b in zip(x,y):
            close(a,b,tolerance)
    else:
        assert math.isfinite(x) and math.isfinite(y) and abs(x-y) <= tolerance, (x,y)


def verify(path):
    value = json.loads(Path(path).read_text(encoding="utf8"))
    config, result = value["config"], value["results"]
    for name, expected in value["source_sha256"].items():
        assert name in {"config.json","mechanisms.py","oracle.py","run.py","requirements.txt"}
        assert hashlib.sha256((BASE/name).read_bytes()).hexdigest() == expected, name
    assert config == json.loads((BASE/"config.json").read_text(encoding="utf8"))
    count = sum(config["lengths"])
    for mode, comparison in result["comparisons"].items():
        oracle = scalar(config, mode)
        close(comparison["loss"], oracle["loss"])
        close(comparison["row_gradient_sums"], oracle["row_gradient_sums"])
        for row, n, term in zip(comparison["gradient"], config["lengths"], oracle["terms"]):
            close(row[:n], [term["derivative_per_token"]]*n)
            close(row[n:], [0.]*(len(row)-n))
        close(comparison["scalar_oracle"]["loss"], oracle["loss"])
    correct = scalar(config)
    base_loss, base_grad = correct["loss"], result["comparisons"]["correct"]["gradient"]
    close(result["microbatches"]["target_weighted"]["loss"], base_loss)
    close(result["microbatches"]["target_weighted"]["gradient"], base_grad)
    # Derive both alternative reductions from independently computed per-token values.
    terms = correct["terms"]
    close(result["response_average"]["loss"], -math.fsum(t["objective_per_token"] for t in terms)/len(terms))
    means = []
    for ids in config["microbatch_rows"]:
        den = sum(config["lengths"][i] for i in ids)
        means.append(-math.fsum(config["lengths"][i]*terms[i]["objective_per_token"] for i in ids)/den)
    close(result["microbatches"]["wrong_equal_means"]["loss"], math.fsum(means)/len(means))
    close(result["zero_signal_groups"]["loss_with_two_zero_groups"], base_loss/3)
    close(result["zero_signal_groups"]["all_gradient"][:4], [[v/3 for v in row] for row in base_grad])
    close(result["zero_signal_groups"]["all_gradient"][4:], [[0.]*len(base_grad[0]) for _ in range(8)])
    queue = result["queue"]
    expected = queue_oracle(config["queue"], config["queue_batch_groups"])
    assert [e["emitted_batch"] for e in queue["events"] if e["emitted_batch"]] == expected["batches"]
    assert queue["events"] == queue["restored_events"]
    assert queue["final_state"] == queue["restored_final_state"]
    assert queue["finish"]["pending_ids"] == expected["remaining"]
    assert len(queue["events"]) == len(config["queue"])
    checkpoint = Path(path).parent/"queue-checkpoint.json"
    assert json.loads(checkpoint.read_text(encoding="utf8")) == queue["checkpoint"]
    for name, expected_hash in json.loads((Path(path).parent/"sha256.json").read_text(encoding="utf8")).items():
        assert name in {"report.json", "queue-checkpoint.json"}
        assert hashlib.sha256((Path(path).parent/name).read_bytes()).hexdigest() == expected_hash
    return {"passed": True, "report": str(path), "valid_targets": count,
            "loss": base_loss, "row_gradient_sums": correct["row_gradient_sums"],
            "queue_batches": expected["batches"], "scope": "independent scalar/gradient/reduction/queue/source checks; no model training"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("report", nargs="?", type=Path, default=DEFAULT)
    args = parser.parse_args()
    print(json.dumps(verify(args.report), ensure_ascii=False, indent=2))
