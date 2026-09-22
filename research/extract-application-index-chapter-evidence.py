"""Select actual saved Lab87 objects for the chapter; no new index/model execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/87-traceable-index"
OUT = LAB / "results/reference-v1"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def doc_chunks(snapshot, doc):
    return [row for row in snapshot["chunks"] if row["body"]["source"]["doc_id"] == doc]


snapshots = {stage: load(OUT / "stages" / stage / "index.json") for stage in ["S0", "S1", "S2", "S3"]}
artifacts = {stage: load(OUT / "stages" / stage / "source-artifacts.json") for stage in snapshots}
report = load(OUT / "report.json")
result = {
    "scope": "selected saved Lab87 artifacts, not a new pipeline run",
    "c01_s0_complete_chunk": doc_chunks(snapshots["S0"], "C01")[0],
    "s1_learner_request": load(OUT / "stages/S1/candidate-pools.json")["learner"]["request"],
    "s1_update_complete": load(OUT / "stages/S1/update.json"),
    "s3_active_pointer": load(OUT / "active.json"),
    "pipeline_p1": load(LAB / "pipeline.json")["profiles"]["P1"],
    "stage_counts": report["stages"],
    "notes_by_stage": {},
    "table_s0": [],
    "source_report_sha256": hashlib.sha256((OUT / "report.json").read_bytes()).hexdigest(),
}
for stage in ["S0", "S3"]:
    source = next(row for row in artifacts[stage] if row["source"]["doc_id"] == "NOTES")
    result["notes_by_stage"][stage] = {
        "normalized_codepoints": len(source["normalized"]["text"]), "blocks": source["blocks"],
        "chunks": [{"kind": row["kind"], "range": [row["body"]["start_codepoint"], row["body"]["end_codepoint"]],
                    "body": row["body"]["text"], "body_codepoints": row["body_codepoints"],
                    "search_codepoints": row["search_codepoints"],
                    "heading_ranges": [[c["span"]["start_codepoint"], c["span"]["end_codepoint"]] for c in row["context"]],
                    "warnings": row["warnings"]} for row in doc_chunks(snapshots[stage], "NOTES")]
    }
for row in doc_chunks(snapshots["S0"], "TABLE"):
    result["table_s0"].append({
        "kind": row["kind"], "range": [row["body"]["start_codepoint"], row["body"]["end_codepoint"]],
        "body": row["body"]["text"], "body_codepoints": row["body_codepoints"],
        "search_codepoints": row["search_codepoints"], "warnings": row["warnings"],
        "context": [{"role": c["role"], "range": [c["span"]["start_codepoint"], c["span"]["end_codepoint"]],
                     "text": c["span"]["text"]} for c in row["context"]],
    })
target = ROOT / "research/reading/application-index-chapter-evidence.json"
with target.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
