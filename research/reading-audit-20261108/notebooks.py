"""Join pinned Datawhale notebooks to reading records. This inventory awards no reading credit."""
from collections import Counter, defaultdict
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESEARCH = ROOT / "research"
targets = {}
for manifest_path in sorted((RESEARCH / "manifests").glob("datawhalechina--*.json")):
    manifest = json.loads(manifest_path.read_bytes())
    for file in manifest["files"]:
        if file["path"].lower().endswith(".ipynb"):
            key = (manifest["repository"], manifest["commit"], file["path"])
            targets[key] = file

records = defaultdict(list)
for path in sorted((RESEARCH / "reading").glob("*.jsonl")):
    with path.open(encoding="utf-8-sig") as source:
        for number, line in enumerate(source, 1):
            if ".ipynb" not in line or "datawhalechina/" not in line:
                continue
            item = json.loads(line)
            if not isinstance(item, dict):
                continue
            key = tuple(item.get(k) for k in ("repository", "commit", "path"))
            if not all(isinstance(v, str) for v in key) or key not in targets:
                continue
            scope = item.get("read_scope") or item.get("scope")
            notes = [k for k in ("knowledge_points", "writing_observations", "technical_caveats", "teaching_observation", "observation") if item.get(k)]
            records[key].append({
                "ledger": path.relative_to(RESEARCH).as_posix(), "line": number,
                "status": item.get("status"), "scope": scope, "note_fields": notes,
            })

rows = []
for key, source in sorted(targets.items()):
    repo, commit, path = key
    evidence = records[key]
    supported = [r for r in evidence if r["status"] == "full_text_read" and r["scope"] and r["note_fields"]]
    if supported:
        state = "full_text_record_with_scope_and_notes"
    elif any(r['status'] == 'duplicate' for r in evidence):
        state = "duplicate_record"
    elif any(r['status'] in ('non_tutorial', 'non_tutorial_source_inspected') for r in evidence):
        state = "non_tutorial_record"
    elif evidence:
        state = "other_record_requires_interpretation"
    else:
        state = "no_exact_git_key_record"
    rows.append({
        "repository": repo, "commit": commit, "path": path, "blob_sha": source["blob_sha"],
        "bytes": source["bytes"], "record_class": state, "records": evidence,
    })

by_status = Counter(row["record_class"] for row in rows)
by_repo = defaultdict(Counter)
for row in rows:
    by_repo[row["repository"]][row["record_class"]] += 1
report = {
    "date": "2026-11-08", "scope": "Notebook paths in the fixed datawhalechina--*.json Git manifests; exact repository/commit/path lookup in top-level reading JSONL ledgers.",
    "new_reading_credit_from_inventory": 0, "notebook_paths": len(rows),
    "distinct_git_blobs": len({row["blob_sha"] for row in rows}),
    "record_classes": dict(by_status), "by_repository": dict(by_repo),
    "limits": "Record classification does not validate all cells, linked exercises, output media or alternate ledger schemas. Shared blobs identify duplicate candidates only.",
    "rows": rows,
}
(HERE / "notebooks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k:report[k] for k in ("notebook_paths","distinct_git_blobs","record_classes")}))
print(json.dumps(Counter(str(r["status"]) for row in rows if row["record_class"] != "full_text_record_with_scope_and_notes" for r in row["records"]),ensure_ascii=False))
