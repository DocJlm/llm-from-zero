"""Evaluate selected weights in a new process using the six held-out requests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import torch

from topic_project import fingerprint, load_rows, predictions, selected_model
from training_diagnostics import configure


def evaluate(path):
    configure()
    selected = torch.load(path, map_location="cpu", weights_only=True)
    model = selected_model(selected)
    rows = load_rows("topic-test.json")
    scores = predictions(model, rows)
    baseline = selected["majority_class"]
    return dict(selected_step=selected["step"], selection_rule=selected["rule"],
                weights_file_sha256=sha256(path.read_bytes()).hexdigest(),
                test_source=fingerprint(rows), test=scores, majority_class=baseline,
                majority_correct=sum(r[2] == baseline for r in rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights",type=Path)
    args=parser.parse_args()
    print(json.dumps(evaluate(args.weights), ensure_ascii=False, indent=2, allow_nan=False))
