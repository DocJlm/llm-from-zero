"""Preserve the pre-implementation prediction; record its one mistaken identity count."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/87-traceable-index"


def load(name):
    return json.loads((LAB / name).read_text(encoding="utf-8"))


def save_new(path, data):
    with path.open("xb") as stream:
        stream.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


manifest = load("source-manifest.json")
entries = {tuple(e["source"].values()): e for e in manifest["sources"]}
s3 = load("stages.json")["stages"][3]
rows = []
for item in s3["sources"]:
    entry = entries[tuple(item["source"].values())]
    raw = (LAB / "sources" / entry["path"]).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    assert actual == entry["raw_sha256"]
    rows.append({"source": entry["source"], "path": entry["path"], "raw_sha256": actual})
assert len(rows) == 8 and len({r["raw_sha256"] for r in rows}) == 8
old = load("expectations.json")
corrected = json.loads(json.dumps(old))
corrected["schema_version"] = "authored-expectations-v2"
corrected["status"] = "v1_preserved_one_S3_prediction_corrected_after_first_test_failure"
corrected["counts_reason"] = ("C01-v1 and MIRROR share bytes in S0. After S1, current C01 is v2 while MIRROR remains v1. "
                              "S3 has eight distinct raw contents, so all eight need the new chunker, with no same-stage chunk hit.")
corrected["stage_counts"]["S3"].update(chunk_calls=8, chunk_hits=0)
save_new(LAB / "expectations-v2.json", corrected)
save_new(ROOT / "research/application-index-expectation-correction-v1.json", {
    "reason": "The original handwritten S3 expectation incorrectly carried S0's duplicate-content pair forward after C01 changed revision.",
    "first_failure_record": "research/application-index-unittest-v1.json",
    "original_preserved": "labs/87-traceable-index/expectations.json",
    "original_sha256": hashlib.sha256((LAB / "expectations.json").read_bytes()).hexdigest(),
    "correction": {"stage": "S3", "old": {"chunk_calls": 7, "chunk_hits": 1}, "new": {"chunk_calls": 8, "chunk_hits": 0}},
    "independent_input_identity_recount": rows,
    "implementation_changed_to_match_expectation": False,
    "limits": "Correction is made after observing a test mismatch; it is not a new pre-implementation prediction or independent review.",
})
print("Original frozen files retained; S3 current raw identities independently counted: 8 distinct.")
