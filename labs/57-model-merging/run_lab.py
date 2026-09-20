"""Fixed selection and one deferred holdout run. Every output directory is new."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from mechanisms import FIXTURE_SHA, file_sha, load_fixture
from protocol import build_selection, holdout_payload, source_identities, validate_selection


def save(path, obj):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="action", required=True)
    select = subs.add_parser("select")
    select.add_argument("--out", required=True)
    final = subs.add_parser("finalize")
    final.add_argument("--selection", required=True)
    final.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite {out}")
    if args.action == "select":
        out.mkdir(parents=True, exist_ok=False)
        try:
            report = build_selection()
            save(out/"selection.json", report)
            print(json.dumps({"status": "validation_complete", "selected_id": report["selection"]["selected_id"], "selection_sha256": file_sha(out/"selection.json"), "holdout_rows_evaluated": 0}))
        except Exception as exc:
            save(out/"failed.json", {"phase": "selection", "error_type": type(exc).__name__, "error": str(exc)})
            raise
    else:
        selection_path = Path(args.selection).resolve()
        selection_bytes = selection_path.read_bytes()
        selection = json.loads(selection_bytes)
        # This rechecks validation only. No holdout evaluation is possible here.
        validate_selection(selection)
        fixture = load_fixture()
        out.mkdir(parents=True, exist_ok=False)
        with (out/"selection.json").open("xb") as stream:
            stream.write(selection_bytes)
        selection_sha = file_sha(out/"selection.json")
        gate = {"schema": "lab57-before-holdout-v1", "state": "started_before_holdout_forward", "created_utc": datetime.now(timezone.utc).isoformat(), "selection_sha256": selection_sha, "fixture_sha256": FIXTURE_SHA, "source_identities": source_identities(), "selected_id": selection["selection"]["selected_id"], "selected_state_sha256": selection["selection"]["selected_state_sha256"], "suite": fixture["protocol"]["heldout_comparison_names"]}
        save(out/"started.json", gate)
        try:
            report = holdout_payload(selection, gate, file_sha(out/"started.json"), selection_sha)
            save(out/"holdout.json", report)
            print(json.dumps({"status": "holdout_complete", "holdout_sha256": file_sha(out/"holdout.json"), "comparison_items": len(report["results"])}))
        except Exception as exc:
            save(out/"failed.json", {"phase": "holdout", "error_type": type(exc).__name__, "error": str(exc), "gate_sha256": file_sha(out/"started.json")})
            raise


if __name__ == "__main__":
    main()
