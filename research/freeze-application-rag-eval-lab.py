"""Validate and freeze Lab92 inputs before implementing its evaluator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/92-rag-evaluation"
DEST = ROOT / "research/application-rag-eval-lab-freeze.json"
assert not DEST.exists()
read = lambda path: json.loads(path.read_text(encoding="utf-8"))
sha = lambda raw: hashlib.sha256(raw).hexdigest()
canonical = lambda obj: json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
files = sorted(LAB.iterdir())
assert len(files) == 13 and all(p.is_file() for p in files)
assert not (LAB / "evaluate.py").exists() and not (LAB / "results").exists()
source_bindings = read(LAB / "source-bindings.json")["files"]
assert len({s["path"] for s in source_bindings}) == len(source_bindings) == 68
for spec in source_bindings:
    raw = (ROOT / spec["path"]).read_bytes()
    assert len(raw) == spec["bytes"] and sha(raw) == spec["sha256"], spec["path"]
cases = {c["case_id"]: c for c in read(LAB / "cases.json")["cases"]}
qrels = {r["case_id"]: r for r in read(LAB / "qrels.json")["labels"]}
responses = {r["response_id"]: r for r in read(LAB / "response-selection.json")["responses"]}
reviews = {r["response_id"]: r for r in read(LAB / "manual-reviews.json")["reviews"]}
controls = read(LAB / "control-specs.json")["controls"]
control_by_id = {c["control_id"]: c for c in controls}
cfg = read(LAB / "config.json")
template = read(ROOT / "labs/91-grounded-answers/template.json")
corpus = read(ROOT / "labs/90-fusion-reranking/corpus.json")["documents"]
records = {r["doc_id"]: r for r in corpus}
authored = read(ROOT / "labs/91-grounded-answers/authored-corpus.json")["records"]
authored_by_id = {r["record_id"]: r for r in authored}
actors = read(ROOT / "labs/90-fusion-reranking/actors.json")["actors"]
queries = {q["id"]: q for q in read(ROOT / "labs/90-fusion-reranking/queries.json")}
r90 = read(ROOT / "labs/90-fusion-reranking/results/reference-v1/report.json")
artifacts90 = {a["path"]: a for a in r90["artifacts"]}
for cid, case in cases.items():
    label = qrels[cid]
    assert (label["evaluation_id"], label["actor_id"], label["query"]) == (case["evaluation_id"], case["actor_id"], case["query"])
    assert len({r["record_id"] for r in label["items"]}) == len(label["items"])
    assert all(r["reason"].strip() for r in label["items"])
    if case["retrieval_source"]:
        source = case["retrieval_source"]
        rel = source["path"].split("results/reference-v1/")[1]
        assert artifacts90[rel]["sha256"] == source["sha256"]
        saved = read(ROOT / source["path"])
        assert saved["request"] == case["query_identity"]
        allowed = [r for r in corpus if set(r["allow_groups"]) & set(actors[case["actor_id"]]["groups"])]
        assert [r["record_id"] for r in label["items"]] == [r["doc_id"] for r in allowed]
        if case["query_id"] != "Q09":
            positives = set(queries[case["query_id"]]["supporting_documents_before_acl"])
            assert all(r["grade"] == int(r["record_id"] in positives) for r in label["items"])
        else:
            assert all(r["grade"] is None for r in label["items"])
    for r in label["items"]:
        source = records.get(r["record_id"]) or authored_by_id[r["record_id"]]
        assert sha(source["text"].encode("utf-8")) == r["text_sha256"]
    if case["packet_source"]:
        packet = read(ROOT / case["packet_source"]["path"])
        assert packet["packet_id"] == case["packet_id"] and packet["request"]["query"] == case["query"]
for fid, review in reviews.items():
    resp = responses[fid]
    saved = read(ROOT / resp["check"]["path"])
    assert review["check_sha256"] == resp["check"]["sha256"]
    assert review["raw_sha256"] == resp["raw"]["sha256"] == saved["raw_sha256"]
    assert review["packet_id"] == resp["packet_id"] == saved["packet_id"]
    assert review["case_id"] == resp["case_id"] and not review["independent_review"]
    if review["review_status"] == "reviewed":
        assert saved["status"] == "needs_support_review"
        parsed = json.loads((ROOT / resp["raw"]["path"]).read_text(encoding="utf-8"))
        assert parsed == saved["parsed"]
        assert len(review["claims"]) == len(parsed["claims"])
        assert len(review["limitations"]) == len(parsed["limitations"])
        packet = read(ROOT / cases[resp["case_id"]]["packet_source"]["path"])
        registry = {r["id"]: r for r in packet["registry"]}
        for index, claim in enumerate(review["claims"]):
            assert claim["claim_index"] == index and claim["text"] == parsed["claims"][index]["text"]
            assert claim["citations"] == parsed["claims"][index]["citations"] and claim["reason"]
            assert type(claim["provided_context_support"]) is bool and type(claim["cited_evidence_support"]) is bool
            assert set(claim["reviewed_record_ids"]) <= {r["record_id"] for r in registry.values()}
            for citation in claim["citations"]:
                source = registry[citation["evidence_id"]]
                assert citation["quote"] in source["text"]
        for index, limitation in enumerate(review["limitations"]):
            assert limitation["index"] == index and limitation["text"] == parsed["limitations"][index]
            assert limitation["judgement"] in ["supported", "unsupported", "uncertain"] and limitation["reason"]
        assert review["task"]["reason"]
    else:
        assert review["claims"] is None and review["limitations"] is None and review["task"] is None
for control in controls:
    original = dict(control)
    identifier = original.pop("design_id")
    assert sha(canonical(original)) == identifier
    assert not control["generation_executed"] and control["input_tokens"] is None
    case = cases[control["case_id"]]
    label = qrels[control["case_id"]]
    assert control["parent_packet_id"] == case["packet_id"]
    relevant = [r["record_id"] for r in label["items"] if r["grade"] == 1]
    packet = read(ROOT / case["packet_source"]["path"])
    baseline = [{k: r[k] for k in ["id", "record_id", "source_revision", "text"]} for r in packet["registry"]]
    if control["arm"] == "baseline":
        assert control["evidence"] == baseline and control["messages"] == packet["encoding"]["messages"]
    elif control["arm"] == "no_context":
        assert control["evidence"] == []
    elif control["arm"] == "remove_support":
        assert control["evidence"] == [r for r in baseline if r["record_id"] not in relevant]
    else:
        assert [r["record_id"] for r in control["evidence"]] == relevant
    assert len({r["id"] for r in control["evidence"]}) == len(control["evidence"])
    for r in control["evidence"]:
        assert r["record_id"] in {x["record_id"] for x in label["items"]}
        src = records.get(r["record_id"]) or authored_by_id[r["record_id"]]
        assert r["text"] == src["text"] and r["source_revision"] == src.get("revision", src.get("source_revision"))
        existing = next((b for b in baseline if b["record_id"] == r["record_id"]), None)
        if existing:
            assert existing == r
    expected_messages = [{"role": "system", "content": template["system"]},
                         {"role": "user", "content": json.dumps({"question": case["query"], "evidence": control["evidence"]}, ensure_ascii=False, indent=2)}]
    assert control["messages"] == expected_messages
assert len(cases) == 13 and len(responses) == len(reviews) == 20 and len(controls) == 24
metric_cases = {c["case_id"]: c for c in read(LAB / "metric-cases.json")["cases"]}
invalids = read(LAB / "invalid-inputs.json")["cases"]
assert len(invalids) == 24
source_by_path = {s["path"]: s for s in source_bindings}
for item in invalids:
    target = item["target"]
    base = (metric_cases if target == "metric_case" else qrels if target == "case_qrels_binding"
            else reviews if target == "review_binding" else control_by_id if target.startswith("control_")
            else source_by_path if target == "source_binding" else {"main_macro": cfg["main_macro"]})[item["base"]]
    # Confirm paths exist now. Do not execute prospective invalid validators here.
    path = item["mutation"]["path"]
    for key in path:
        if key == "binary_relevance_threshold" and key not in base:
            break
        base = base[key]
    assert item["expected_code"] and item["purpose"]
manifest = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p.read_bytes())} for p in files]
result = {"schema_version": "lab92-input-freeze-v1", "date": "2026-10-06",
          "all_passed": True, "files": manifest, "source_bindings_checked": 68,
          "counts": {"cases": 13, "responses": 20, "reviewed": 10, "controls": 24, "invalid": 24, "math_cases": 10},
          "scope": "Pre-implementation shape/source/ACL/query/response/review/control binding and frozen mutation paths. Not metric execution, independent semantic review or generation.",
          "evaluator_exists": False, "scoring_executed": False, "tokenizer_execution": False,
          "model_execution": False, "automatic_judge": False,
          "remaining": ["Implement evaluator and meaningful tests", "Run saved-output evaluation",
                        "Complete chapter sections5-8 and six solutions", "Full chapter/site checks",
                        "Independent review and full-edition acceptance"]}
DEST.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({k: v for k, v in result.items() if k != "files"}, ensure_ascii=False, indent=2))
