"""Append individually authored observations; never infer reading from files."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
batch = json.loads((root / sys.argv[1]).read_text(encoding="utf-8"))
assert isinstance(batch, list) and batch
for row in batch:
    assert row.get("source") and row.get("status") and row.get("observation")
with (root / "reading-progress.jsonl").open("a", encoding="utf-8", newline="\n") as f:
    for row in batch:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(json.dumps({"appended": len(batch)}, ensure_ascii=False))
