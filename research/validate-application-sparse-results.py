"""Read back the actual saved CLI artifacts independently of retrieval.py."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/88-lexical-retrieval"
OUT = LAB / "results/reference-v1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    raw = path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


report = read(OUT / "report.json")
expected = read(LAB / "expectations.json")
freeze = read(ROOT / "research/application-sparse-fixtures-freeze-v1.json")
for record in freeze["fixtures"]:
    assert digest(ROOT / record["path"]) == record
saved_paths = {row["path"] for row in report["artifacts"]}
actual_paths = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()} - {"report.json"}
assert saved_paths == actual_paths and len(saved_paths) == len(report["artifacts"])
for record in report["artifacts"]:
    path = (OUT / record["path"]).resolve()
    assert path.is_relative_to(OUT.resolve())
    raw = path.read_bytes()
    assert len(raw) == record["bytes"] and hashlib.sha256(raw).hexdigest() == record["sha256"], record["path"]
copied = 0
for path in (OUT / "inputs").rglob("*"):
    if path.is_file():
        relative = path.relative_to(OUT / "inputs")
        original = ROOT / relative.relative_to("upstream") if relative.parts[0] == "upstream" else LAB / relative
        assert path.read_bytes() == original.read_bytes(), relative
        copied += 1
analysis = read(OUT / "analysis-results.json")
for row in analysis:
    assert row["occurrences"] == expected["analysis"][row["input"]["case_id"]]

occurrence_count, document_count, matched_count, contributions_checked = 0, 0, 0, 0
main_scores, lab_summaries = [], []
views, responses = {}, {}
for family, expectations in [("toy",expected["scenarios"]),("lab87",expected["lab87"])]:
    for name, wanted in expectations.items():
        base = OUT / family / name
        view, response = read(base/"view.json"), read(base/"response.json")
        comparison = read(base/"scan-comparison.json")
        assert comparison["same_view_and_response"] is True
        assert response["status"] == wanted["status"]
        assert response["retrieval_id"] == view["retrieval_id"] == response["request"]["retrieval_id"]
        lengths, df, cf, postings = {}, Counter(), Counter(), {}
        empty = []
        for doc_id, doc in view["documents"].items():
            document_count += 1
            text = doc["search_text"]
            assert hashlib.sha256(text.encode("utf-8")).hexdigest() == doc["payload_sha256"]
            counts = Counter()
            last = 0
            for token in doc["occurrences"]:
                assert last <= token["start"] < token["end"] <= len(text)
                assert text[token["start"]:token["end"]] == token["surface"]
                counts[token["term"]] += 1
                occurrence_count += 1
                last = token["end"]
            assert dict(counts) == doc["tf"] and sum(counts.values()) == doc["length"]
            if counts:
                lengths[doc_id] = doc["length"]
                df.update(counts.keys())
                cf.update(counts)
                for term, count in counts.items():
                    postings.setdefault(term,[]).append({"doc_id":doc_id,"tf":count})
            else:
                empty.append(doc_id)
        n, total = len(lengths), sum(lengths.values())
        assert view["allowed_count"] == len(view["documents"]) and view["excluded_empty"] == empty
        assert view["statistics"] == {"N":n,"total_length":total,"average_length":total/n if n else None,
                                      "lengths":lengths,"df":dict(df),"cf":dict(cf)}
        assert view["postings"] == postings
        assert n == wanted["N"]
        ranked = response["ranked"]
        matched_count += len(ranked)
        assert ranked == sorted(ranked, key=lambda row:(-row["score"],row["doc_id"]))
        assert response["top"] == ranked[:response["request"]["top_k"]]
        for row in ranked:
            assert row["doc_id"] in view["documents"]
            doc = view["documents"][row["doc_id"]]
            assert row["provenance"] == doc["provenance"] and row["record_sha256"] == doc["record_sha256"]
            assert any(c["tf"] > 0 for c in row["contributions"])
            for contribution in row["contributions"]:
                assert contribution["tf"] == doc["tf"].get(contribution["term"],0)
                assert contribution["df"] == df.get(contribution["term"],0)
                assert math.isfinite(contribution["contribution"])
                contributions_checked += 1
            assert row["score"] == math.fsum(c["contribution"] for c in row["contributions"])
        if family == "toy":
            assert [row["doc_id"] for row in ranked] == wanted["ranked_ids"]
            assert [row["doc_id"] for row in response["top"]] == wanted["top_ids"]
            by_id = {row["doc_id"]:row for row in ranked}
            for doc_id, hand_rows in wanted.get("hand_scores",{}).items():
                hand_score = math.fsum(math.log(c["idf_log_argument"][0]/c["idf_log_argument"][1])
                                      * c["tf_factor"][0]/c["tf_factor"][1] for c in hand_rows)
                assert math.isclose(by_id[doc_id]["score"],hand_score,rel_tol=1e-12,abs_tol=1e-12)
            views[name], responses[name] = view, response
            if name == "main":
                main_scores = [{"doc_id":row["doc_id"],"score":row["score"]} for row in ranked]
        else:
            assert sorted(view["documents"]) == sorted(wanted["allowed_ids"])
            for doc in view["documents"].values():
                source = doc["provenance"]["body"]["source"]
                assert source["doc_id"] not in wanted["forbidden_source_doc_ids"]
                if source["doc_id"] == "C01":
                    assert source["source_revision"] == wanted["c01_revision"]
            lab_summaries.append({"case_id":name,"N":n,"df_learning_rate":df.get("学习率",0),
                                  "ranked_sources":[row["provenance"]["body"]["source"]["doc_id"] for row in ranked]})
for pair in expected["comparison_pairs"]:
    before, after = pair["before"], pair["after"]
    assert views[before]["statistics"] == views[after]["statistics"]
    assert responses[before]["ranked"] == responses[after]["ranked"]
invalid = read(OUT/"invalid-results.json")
assert len(invalid) == len(expected["invalid"]) == 42
for row in invalid:
    assert row["status"] == "rejected" and row["error"] == expected["invalid"][row["case"]["case_id"]]
    assert row["state_unchanged"] is True and row["state_before"] == row["state_after"]
    if row["fault_trace"]:
        assert row["fault_trace"]["before_sha256"] != row["fault_trace"]["after_sha256"]
for row in read(LAB/"lab87-inputs.json")["bindings"]:
    assert digest(ROOT/row["path"]) == row
tests = read(ROOT/"research/application-sparse-tests-v1.json")
assert tests["exit_code"] == 0
for row in tests["identities"]:
    assert digest(ROOT/row["path"]) == row
acceptance = {
    "date":"2026-10-05","all_passed":True,"scope":"Read back one actual CLI run, copies, spans, statistics, postings, scores and complete frozen expectations. No model/retrieval-quality or independent-review claim.",
    "test_tool_output":"845312","cli_tool_output":"b2df3e",
    "test_report":digest(ROOT/"research/application-sparse-tests-v1.json"),"cli_report":digest(OUT/"report.json"),
    "artifacts_checked":len(saved_paths),"input_copies_checked":copied,"analysis_cases":len(analysis),
    "views_checked":len(expected["scenarios"])+len(expected["lab87"]),
    "document_occurrences_checked":document_count,"token_occurrence_roundtrips":occurrence_count,
    "matched_rows_checked":matched_count,"contribution_rows_checked":contributions_checked,
    "invalid_inputs_rejected_with_unchanged_state":len(invalid),"actual_binding_faults":sum(bool(row["fault_trace"]) for row in invalid),
    "main_scores":main_scores,"lab87_views":lab_summaries,
    "author_review":"bounded checks only; independent review not performed",
    "remaining":["complete 1506 sections 4-8 and six exercises","full-chapter review/integration/build/browser","independent and whole-book final review"]}
target = ROOT/"research/application-sparse-lab-validation.json"
with target.open("xb") as stream:
    stream.write((json.dumps(acceptance,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({k:acceptance[k] for k in ["all_passed","artifacts_checked","input_copies_checked","views_checked",
                                         "token_occurrence_roundtrips","matched_rows_checked","main_scores"]},ensure_ascii=False))
