"""Record receipt of the manual task pack; no scoring or model execution."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
note = root / "research/reading/evaluation-task-pack-author-note.md"
rows = re.findall(r"^\|([^|]+)\|(\d+)\|([a-f0-9]{64})\|$", note.read_text(encoding="utf-8"), re.M)
assert len(rows) == 8


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(root).as_posix(), "bytes": len(data), "sha256": sha256(data).hexdigest()}


files = []
for name, size, digest in rows:
    actual = identity(root / "labs/82-task-evaluation" / name)
    assert actual["bytes"] == int(size) and actual["sha256"] == digest, actual
    files.append(actual)
review = identity(root / "research/reading/evaluation-task-pack-independent-review.md")
assert review["sha256"] == "5f87c6b9caa08456a11f6aba0b535f4a59815daebc01391bc027bc44473ce22d"
assert identity(note)["sha256"] == "45ef1a7eb1d49f7af3c307e59f7a45ba4838daa6e5e5a16984c21f9dcb4d6440"
report = {
    "received_utc": datetime.now(timezone.utc).isoformat(),
    "status": "Manual Lab82 package and independent review received; no model result or website acceptance implied.",
    "files": files,
    "author": identity(note),
    "independent_review": review,
    "root_read_scope": "All eight package files read in full before final changes; final Q01/E08 rubric and README diffs read, author note and independent review including closure read in full.",
    "checks": "Eight source-file identities compared with the author note; review identity checked. Author and reviewer performed the documented JSON/CSV and source/association checks. This receipt does not rerun them.",
    "resolved": ["Q01 explicitly requires the update process already requested in its stem.", "E08 does not secretly require a full calculation process absent from its stem.", "Lab81 is described as a run/manual-grading record protocol, not an automatic content grader."],
    "execution_scope": "No lab imports, scoring, statistical calculations, model calls, training, network requests or tests. Four stored outputs are authored teaching examples.",
}
target = root / "research/evaluation-task-pack-acceptance.json"
assert not target.exists(), "Receipt already exists; do not overwrite history."
target.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"verified_files": len(files), "status": report["status"]}, ensure_ascii=False))
