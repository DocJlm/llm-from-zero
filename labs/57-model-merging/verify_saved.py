"""Recompute the saved protocol; auditing never changes the selected recipe."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from mechanisms import LAB, file_sha
from protocol import compare, holdout_payload, validate_selection


def verify(directory):
    directory = Path(directory)
    selection_path = directory/"selection.json"
    gate_path = directory/"started.json"
    report_path = directory/"holdout.json"
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    validate_selection(selection)
    expected = holdout_payload(selection, gate, file_sha(gate_path), file_sha(selection_path))
    compare(expected, saved, "holdout")
    return {"status": "saved_protocol_recomputed", "selected_id": selection["selection"]["selected_id"], "selection_sha256": file_sha(selection_path), "gate_sha256": file_sha(gate_path), "holdout_sha256": file_sha(report_path), "validation_records": 25, "holdout_items": 12, "interpretation": "Deterministic audit of already disclosed results, no new selection or unseen test."}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", default=str(LAB/"results/reference-v1/holdout"))
    args=parser.parse_args()
    print(json.dumps(verify(args.directory)))
