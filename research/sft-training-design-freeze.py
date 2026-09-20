"""Freeze this proposed design; no training is authorized or executed here."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "research/reading/sft-training-design-freeze.json"


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        record = json.loads(DEST.read_text(encoding="utf-8"))
    else:
        if DEST.exists():
            raise SystemExit("Freeze exists; use --verify, do not replace")
        paths = sorted(set(ROOT.glob("research/sft-training-design-*")) |
                       set(ROOT.glob("research/reading/sft-training-design-*")))
        sources = json.loads((ROOT / "research/reading/sft-training-design-protocol-audit.json").read_text(encoding="utf-8"))["sources_read_or_inspected"]
        record = {"schema": "sft-training-design-freeze-v1", "date": "2026-09-20",
                  "status": "design_complete_pending_root_implementation_authorization",
                  "artifacts": [identity(p) for p in paths if p.is_file() and p != DEST],
                  "inherited_sources": [{k: row[k] for k in ["path", "bytes", "sha256"]} for row in sources],
                  "actual_execution": "trusted local checkpoint metadata/tensor-shape read; data/coverage/length arithmetic only; no model forward or training"}
    for row in record["artifacts"] + record["inherited_sources"]:
        assert identity(ROOT / row["path"]) == row, row["path"]
    if not args.verify:
        with DEST.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps({"status": "verified" if args.verify else "created_and_verified",
                      "artifacts": len(record["artifacts"]), "inherited_sources": len(record["inherited_sources"]),
                      "freeze_sha256": hashlib.sha256(DEST.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
