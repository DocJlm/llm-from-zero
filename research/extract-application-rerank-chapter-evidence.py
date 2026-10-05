"""Create exact teaching projections of already checked results, with analysis labels separate."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"labs/90-fusion-reranking/results/reference-v1"
report=json.loads((BASE/"report.json").read_text(encoding="utf-8"))
manifest={r["path"]:r for r in report["artifacts"]}
used=set()


def take(name):
    raw=(BASE/name).read_bytes();expected=manifest[name]
    assert len(raw)==expected["bytes"] and hashlib.sha256(raw).hexdigest()==expected["sha256"]
    used.add(name)
    return json.loads(raw)


def projection(result):
    docs={r["doc_id"]:r["search_text"] for r in result["common_view"]["candidates"]}
    return {"query":result["request"]["query"],"status":result["status"],
            "rerank_pool":[r["doc_id"] for r in result["rerank_pool"]],
            "final":[{"doc_id":r["doc_id"],"logit":r["logit"],"text":docs[r["doc_id"]]} for r in result["final"]]}


main=take("requests/toy-learner-Q01-main.json")
no_answer=take("requests/toy-learner-Q08-main.json")
q04=take("requests/toy-learner-Q04-main.json")
labels={r["id"]:r for r in take("inputs/lab90/queries.json")}
depth=[]
for q in ["Q01","Q04","Q08"]:
    for variant in ["shallow","main","deep"]:
        r=take(f"requests/toy-learner-{q}-{variant}.json")
        supporting=set(labels[q]["supporting_documents_before_acl"])&{d["doc_id"] for d in r["common_view"]["candidates"]}
        pool=[d["doc_id"] for d in r["rerank_pool"]]
        final=[d["doc_id"] for d in r["final"]]
        depth.append({"query_id":q,"variant":variant,"pool":pool,"final":final,
                      "manually_labeled_support_in_allowed_set":sorted(supporting),
                      "support_in_pool":sorted(supporting&set(pool)),"support_in_final":sorted(supporting&set(final)),
                      "label_scope":"Post-hoc analysis of pre-frozen manual support labels, not ranker inputs."})
diagnostics=take("pair-diagnostics.json")
pair_entries={d["id"]:take("pairs/"+d["pair_id"]+".json") for d in diagnostics}
long=pair_entries["truncated-negative-tail"]
literal=pair_entries["literal-special"]
literal_rows=[]
for t in literal["trace"]["tokens"]:
    if not t["template_special"] and t["id"] in [1,250001]:
        literal_rows.append({**t,"native_position_id":literal["batch"]["native_position_ids"][t["position"]]})
original=take("requests/lab87-S3-learner-main.json")["final"][0]
sanity_path=ROOT/"research/results/application-rerank-model-sanity-v1.json"
sanity_raw=sanity_path.read_bytes()
sanity=json.loads(sanity_raw)
comparison=[]
for r in sanity["single"]:
    actual=take("pairs/"+r["pair_id"]+".json")
    comparison.append({"pair_id":r["pair_id"],"test_single_logit":r["logit"],"formal_logit":actual["logit"],
                       "absolute_difference":abs(r["logit"]-actual["logit"])})
evidence={
    "date":"2026-10-06","scope":"Saved actual CPU projections only; no new inference.",
    "source_report":{"path":(BASE/"report.json").relative_to(ROOT).as_posix(),
                     "sha256":hashlib.sha256((BASE/"report.json").read_bytes()).hexdigest()},
    "main_request":main["request"],"main_routes":{"query":main["request"]["query"],"routes":main["routes"],"fusion":main["fusion"]},
    "main_projection":projection(main),"q04_projection":projection(q04),"no_support_projection":projection(no_answer),
    "depth_comparison":depth,
    "truncation_projection":{"query":long["trace"]["query"],"document_codepoints":len(long["trace"]["document"]),
                             "document_utf8_sha256":hashlib.sha256(long["trace"]["document"].encode()).hexdigest(),
                             "document_tail":long["trace"]["document"][-20:],
                             "full_length":long["trace"]["full_length"],"kept_length":long["trace"]["kept_length"],
                             "document_tokens_removed":long["trace"]["document_tokens_removed"],"logit":long["logit"]},
    "literal_special_projection":{"query":literal["trace"]["query"],"document":literal["trace"]["document"],
                                  "native_content_special_tokens":literal_rows,"logit":literal["logit"]},
    "original_source_projection":{"doc_id":original["doc_id"],"pair_id":original["pair_id"],"logit":original["logit"],
                                  "record_sha256":original["record_sha256"],"text_sha256":original["text_sha256"],
                                  "source_parts":original["source_parts"]},
    "model_sanity_record":{"path":sanity_path.relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(sanity_raw).hexdigest()},
    "test_vs_formal_composition_comparison":comparison,
    "verified_artifacts":sorted(used),
}
target=ROOT/"research/reading/application-rerank-chapter-evidence.json"
with target.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(evidence,stream,ensure_ascii=False,indent=2);stream.write("\n")
print(json.dumps({"verified_artifacts":len(used),"depth_rows":len(depth),"pair_composition_differences":comparison,
                  "truncation":evidence["truncation_projection"]},ensure_ascii=False,indent=2))
