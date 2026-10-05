"""Apply the explicit second reading checkpoint, preserving previous statuses."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def identity(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


manifest_path = "research/manifests/application-dense-sources.json"
ledger_path = "research/reading/application-dense-source-ledger.json"
manifest = read(manifest_path)
ledger = read(ledger_path)
assert "revision" not in manifest and "revision" not in ledger, "One-time second checkpoint"
wrapper = read(".references/application-dense-sources/st-v2.2.2/acquisition.json")
for row in wrapper["files"]:
    current = identity(row["path"])
    assert current["bytes"] == row["bytes"] and current["sha256"] == row["sha256"]
manifest["wrapper_sources"] = wrapper
manifest["reading_notes_followup"] = [identity(p) for p in [
    "research/reading/application-dense-dpr-primary.md",
    "research/reading/application-dense-wrapper-primary.md"]]

entries = ledger["entries"]
dpr = next(row for row in entries if row["source"] == "dpr-acl-2020.pdf")
dpr_old = dict(dpr)
dpr.clear()
dpr.update(source="dpr-acl-2020.pdf", status="full_paper_text_and_page_images_read",
           reading_date="2026-10-05", scope="All13 pages, Figure1, Tables1-7, references, AppendicesA-D.",
           text_evidence=["227c33:p1-2", "eb55ae:p3-4", "630a69:p5-6",
                          "8249da:p7-8", "5bc2d9:p9-11", "0b4aba:p12-13"],
           page_images=list(range(1, 14)), render_evidence="ca2e93",
           notes="research/reading/application-dense-dpr-primary.md",
           not_performed=["code reading", "DPR weights download", "training", "benchmark reproduction"],
           previous_status=dpr_old)
bge = next(row for row in entries if row["source"] == "bge-small-zh-v1.5/configuration")
bge["previous_open_questions"] = bge.pop("open_questions")
bge["resolved_by_static_historical_source"] = "research/reading/application-dense-wrapper-primary.md"
for row in wrapper["files"]:
    path = row["upstream_path"]
    bounded = path == "sentence_transformers/SentenceTransformer.py"
    entries.append({"source": row["path"], "repository": wrapper["repository"], "commit": wrapper["commit"],
                    "status": "bounded_source_read" if bounded else "full_source_file_read",
                    "reading_date": "2026-10-05",
                    "scope": "lines20-211,315-326,810-843 only" if bounded else "Entire fixed source file.",
                    "text_evidence": ["5b6ab2" if bounded else "ae738c"],
                    "notes": "research/reading/application-dense-wrapper-primary.md",
                    "not_performed": ["installation", "import", "model execution"]})
for path, value in [(manifest_path, manifest), (ledger_path, ledger)]:
    value["revision"] = 2
    value["updated_utc"] = datetime.now(timezone.utc).isoformat()
    (ROOT / path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
assert not (ROOT / "labs/89-retrieval-vectors").exists(), "This checkpoint does not implement a Lab"
print(json.dumps({"revision": 2, "new_source_files_verified": len(wrapper["files"]),
                  "DPR_pages_actually_read": 13, "reading_entries": len(entries),
                  "weights_downloaded": False, "model_executed": False}, ensure_ascii=False))
