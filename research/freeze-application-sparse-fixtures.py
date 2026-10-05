"""Check fixture self-consistency and seal exact bytes before any retriever implementation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/88-lexical-retrieval"
assert not (LAB / "retrieval.py").exists()


def load(name):
    return json.loads((LAB / name).read_text(encoding="utf-8"))


def lines(name):
    return [json.loads(line) for line in (LAB / name).read_text(encoding="utf-8").splitlines()]


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


expect = load("expectations.json")
scenarios = lines("scenarios.jsonl")
analysis = lines("analysis-inputs.jsonl")
invalid = lines("invalid-inputs.jsonl")
linked = load("lab87-inputs.json")
for rows, key in [(scenarios,"scenarios"),(analysis,"analysis"),(invalid,"invalid"),(linked["cases"],"lab87")]:
    names = [r["case_id"] for r in rows]
    assert len(names) == len(set(names)) and set(names) == set(expect[key]), key
for row in scenarios:
    assert set(row["input"]) == {"snapshot","profiles","analyzer","scoring"}
    assert set(row["request"]) == {"actor_id","query","top_k","index_id","policy_id","retrieval_id"}
    assert set(row["input"]["snapshot"]) == {"schema_version","collection_id","revision","documents"}
    for key in ["index_id","policy_id","retrieval_id"]:
        assert len(row["request"][key]) == 64
for row in analysis:
    last = 0
    for token in expect["analysis"][row["case_id"]]:
        assert last <= token["start"] < token["end"] <= len(row["text"])
        assert row["text"][token["start"]:token["end"]] == token["surface"]
        last = token["end"]
for row in linked["bindings"]:
    assert identity(ROOT / row["path"]) == row, row["path"]
report = {
    "date":"2026-10-05","phase":"before_Lab88_implementation",
    "implementation_absent":True,"all_self_consistency_checks_passed":True,
    "scope":"Unique cases, complete object keys, request digest shapes, manual span roundtrips and 15 inherited upstream identities. No tokenizer, retriever or model execution.",
    "counts":{"scenarios":len(scenarios),"analysis":len(analysis),"invalid":len(invalid),"lab87":len(linked["cases"])},
    "fixtures":[identity(p) for p in sorted(LAB.iterdir()) if p.is_file()],
    "design":identity(ROOT/"research/reading/application-sparse-lab-design.md"),
    "authoring_script":identity(ROOT/"research/author-application-sparse-fixtures.py"),
    "independent_review":"not_performed",
    "pending":"Implement without reading expectations; run necessary behavior tests, retain failures, then actual CLI and artifact validation."
}
out = ROOT / "research/application-sparse-fixtures-freeze-v1.json"
with out.open("xb") as stream:
    stream.write((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"frozen_files":len(report["fixtures"]),**report["counts"],"all_passed":True},ensure_ascii=False))
