"""Freeze authored arithmetic inputs before writing/running the calculator."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "research/reading/application-rag-eval-hand-inputs.json"
raw = path.read_bytes()
data = json.loads(raw)
assert data["execution"] == "not_yet_run"
assert len(data["cases"]) == 10
assert len({r["case_id"] for r in data["cases"]}) == 10
for row in data["cases"]:
    assert all(type(k) is int and k > 0 for k in row["cutoffs"])
    assert len(row["cutoffs"]) == len(set(row["cutoffs"]))
    assert all(v is None or type(v) is int and 0 <= v <= 3 for v in row["grades"].values())
    if row["case_id"] not in {"H06", "H07"}:
        assert len(row["ranking"]) == len(set(row["ranking"]))
        assert set(row["ranking"]) <= row["grades"].keys()
assert set(data["aggregation_exercise"]["members"]) <= {r["case_id"] for r in data["cases"]}
result = {"date": datetime.now(timezone.utc).isoformat(), "status": "inputs_frozen_before_calculator",
          "input": {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
          "cases": 10, "aggregation_members": data["aggregation_exercise"]["members"],
          "validation": "JSON shape/IDs/bounded grades/cutoffs only; no metric execution",
          "not_yet_done": ["calculator", "numeric output", "Lab92 complete inputs/implementation", "1510 chapter"]}
with (ROOT / "research/application-rag-eval-hand-freeze.json").open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
