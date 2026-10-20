"""Check two adversarial copies against a named auditor; save observed outcomes."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "labs/122-capability-project/results/data-stage-v1/prepared"
parser = argparse.ArgumentParser()
parser.add_argument("--auditor", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()
output = ROOT / args.output
assert not output.exists()
source = ROOT / args.auditor
spec = importlib.util.spec_from_file_location("type_audit_probe", source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
# The preserved source still refers to the original Lab root, as in its actual run.
module.HERE = ROOT / "labs/122-capability-project"
module.ROOT = ROOT
temp_parent = Path(tempfile.gettempdir()).resolve()
root = Path(tempfile.mkdtemp(prefix="lab122-types-")).resolve()
assert root.parent == temp_parent and root.name.startswith("lab122-types-")
results = []
try:
    for case in ["float-reference", "swapped-ids"]:
        target = root / case
        shutil.copytree(PREPARED, target)
        rows = [json.loads(b) for b in (target / "new-train.jsonl").read_bytes().splitlines()]
        cpu_groups = set(json.loads((target / "groups.json").read_bytes())["cpu"]["train"])
        indexes = [i for i, r in enumerate(rows) if r["parent_id"] not in cpu_groups and r["case"] == "complete"][:2]
        i, j = indexes
        if case == "float-reference":
            answer = json.loads(rows[i]["answer"])
            answer["value"] = float(answer["value"])
            rows[i]["answer"] = json.dumps(answer, separators=(",", ":"))
        else:
            rows[i]["id"], rows[j]["id"] = rows[j]["id"], rows[i]["id"]
        changed = b"".join((json.dumps(r, separators=(",", ":")) + "\n").encode() for r in rows)
        (target / "new-train.jsonl").write_bytes(changed)
        manifest = json.loads((target / "manifest.json").read_bytes())
        row = next(r for r in manifest["files"] if r["path"] == "new-train.jsonl")
        row.update(bytes=len(changed), sha256=hashlib.sha256(changed).hexdigest())
        (target / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        try:
            module.audit(target)
        except ValueError as error:
            accepted, reason = False, str(error)
        else:
            accepted, reason = True, None
        results.append({"case": case, "accepted": accepted, "error": reason})
finally:
    assert root.resolve() == root and root.parent == temp_parent and root.name.startswith("lab122-types-")
    assert not root.is_symlink()
    shutil.rmtree(root)
record = {"auditor": args.auditor, "auditor_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "cases": results, "cleanup_verified": not root.exists(),
          "scope": "resealed synthetic corrupt copies; no models or original-data edits"}
output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print(json.dumps(record))
