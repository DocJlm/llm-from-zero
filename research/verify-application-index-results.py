"""Read-only verification of the saved reference run; does not rebuild any index."""
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/87-traceable-index"
OUT = LAB / "results/reference-v1"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def file_record(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


report = load(OUT / "report.json")
expected = load(LAB / "expectations-v2.json")
actual_artifacts = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file() and p.name != "report.json"}
assert actual_artifacts == {row["path"] for row in report["artifacts"]}
for row in report["artifacts"]:
    raw = (OUT / row["path"]).read_bytes()
    assert (len(raw), sha(raw)) == (row["bytes"], row["sha256"])
copies = []
for path in (OUT / "inputs").rglob("*"):
    if path.is_file():
        original = LAB / path.relative_to(OUT / "inputs")
        assert path.read_bytes() == original.read_bytes()
        copies.append(path.relative_to(OUT).as_posix())
assert (LAB / "location.schema.json").read_bytes() == (ROOT / "research/reading/application-index-location-v1.schema.json").read_bytes()
manifest = load(LAB / "source-manifest.json")
raws = {tuple(row["source"][key] for key in ("collection_id", "doc_id", "source_revision")):
        (LAB / "sources" / row["path"]).read_bytes() for row in manifest["sources"]}
span_count, stage_views = 0, []
snapshots = {}
for entry in report["stages"]:
    name = entry["stage"]
    snapshot = load(OUT / "stages" / name / "index.json")
    snapshots[name] = snapshot
    cold = load(OUT / "stages" / name / "full-rebuild.json")
    update = load(OUT / "stages" / name / "update.json")
    assert cold["same_current_records"] and cold["snapshot"] == snapshot
    assert update["counts"] == expected["stage_counts"][name]
    assert update["updates"] == expected["update_events"][name]
    descriptor = {key: value for key, value in snapshot.items() if key != "index_id"}
    assert sha(canon(descriptor)) == snapshot["index_id"] == entry["index_id"]
    pools = load(OUT / "stages" / name / "candidate-pools.json")
    for actor, pool in pools.items():
        assert pool["doc_ids"] == expected["access"][name][actor + "_docs"]
        allowed = {row["chunk_id"] for row in snapshot["chunks"] if actor in row["access"]["allow_groups"]}
        assert set(pool["chunk_ids"]) == allowed
    for record in snapshot["chunks"]:
        assert sha(canon(record["descriptor"])) == record["chunk_id"]
        payload = record["search_text"].encode("utf-8")
        assert sha(payload) == record["payload_sha256"]
        assert (len(record["search_text"]), len(payload)) == (record["search_codepoints"], record["search_utf8_bytes"])
        locations = [record["body"], *(c["span"] for c in record["context"])]
        assert "\n".join([*(c["span"]["text"] for c in record["context"]), record["body"]["text"]]) == record["search_text"]
        for location in locations:
            key = tuple(location["source"][k] for k in ("collection_id", "doc_id", "source_revision"))
            original = raws[key]
            normalized = original.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
            assert sha(original) == location["raw_sha256"]
            assert sha(normalized.encode("utf-8")) == location["normalized_sha256"]
            assert normalized[location["start_codepoint"]:location["end_codepoint"]] == location["text"]
            assert original[location["start_byte"]:location["end_byte"]].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n") == location["text"]
            span_count += 1
    stage_views.append({
        **entry, "counts_by_doc": dict(Counter(row["body"]["source"]["doc_id"] for row in snapshot["chunks"])),
        "pools": {actor: {"chunks": len(pool["chunk_ids"]), "docs": pool["doc_ids"]} for actor, pool in pools.items()},
        "warnings": dict(Counter(flag for row in snapshot["chunks"] for flag in row["warnings"])),
    })
invalid = load(OUT / "invalid-results.json")
assert {row["id"]: row["actual_error"] for row in invalid} == expected["expected_invalid_errors"]
assert all(row["state_unchanged"] for row in invalid)
faults = load(OUT / "cache-fault-results.json")
assert len(faults) == 4
assert all(row["actual_error"] == "cache_identity_mismatch" and row["state_unchanged"]
           and row["attempt"]["active_before"] == row["attempt"]["active_after"] for row in faults)
boundaries = load(OUT / "boundary-results.json")
assert len(boundaries) == 8 and all(row["status"] == "accepted" for row in boundaries)
record = {
    "status": "author_review_six_behavior_groups_and_saved_artifact_identity_passed",
    "independent_review": "not_performed",
    "scope": "Lab87 only; no new formal chapter, website build, model/API run, embedding quality or production authorization claim.",
    "first_unittest": {"record": "research/application-index-unittest-v1.json", "tool_output": "abe70e",
                       "result": "5 groups passed; S3 handwritten cache-count expectation wrong; preserved"},
    "corrected_unittest": {"record": "research/application-index-unittest-v2.json", "tool_output": "915526",
                           "result": "6 groups passed; implementation not changed for this correction"},
    "formal_cli": {"tool_output": "f016a4", "exit_code": 0, "output": OUT.relative_to(ROOT).as_posix()},
    "author_full_second_read": {"files": ["labs/87-traceable-index/index.py", "labs/87-traceable-index/test_index.py",
                                        "labs/87-traceable-index/README.md"],
                                "tool_outputs": ["6818a2", "953d74", "48e26f"],
                                "notes": [
                                    "Original byte maps flow from LF-only parser line positions, never content search.",
                                    "Cache counts cover each incremental stage only; cold rebuilds and diagnostics do extra real work.",
                                    "Content-addressed cache envelopes are accidental-corruption checks, not authenticated evidence against a malicious writer.",
                                    "State-copy commit and on-disk pointer replacement are single-process teaching mechanics, not database or crash-durability proof.",
                                    "Fixed-window codepoints can split grapheme clusters; B02 preserves the counterexample.",
                                    "README first paragraph clarified that MIRROR equals old C01, not the new revision.",
                                ]},
    "verified_nonreport_artifacts": len(report["artifacts"]), "verified_input_copies": len(copies),
    "verified_stage_source_spans": span_count, "stages": stage_views,
    "invalid_error_counts": dict(Counter(row["actual_error"] for row in invalid)),
    "real_cache_faults": len(faults),
    "versions": report["versions"],
    "files": [file_record(p) for p in [
        LAB / "index.py", LAB / "test_index.py", LAB / "README.md", LAB / "expectations.json", LAB / "expectations-v2.json",
        OUT / "report.json", ROOT / "research/application-index-unittest-v1.json",
        ROOT / "research/application-index-unittest-v2.json", ROOT / "research/application-index-expectation-correction-v1.json"]],
    "remaining": ["1505 sections 4-8 and six full exercise solutions", "independent review", "formal integration and website checks", "full first-edition completion"],
}
with (ROOT / "research/application-index-lab-validation.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({key: record[key] for key in ["verified_nonreport_artifacts", "verified_input_copies", "verified_stage_source_spans", "stages", "invalid_error_counts"]}, ensure_ascii=False, indent=2))
