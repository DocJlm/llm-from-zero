"""Read saved CPU evidence and source ranges; never rerun tokenizer, encoder or reranker."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/90-fusion-reranking"
BASE=LAB/"results/reference-v1"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def identity(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def file_record(path):
    raw=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


run=read(ROOT/"research/application-rerank-run-v1.json")
assert run["exit_code"]==0
post_run_updates=[]
for row in run["sources"]:
    name=Path(row["path"]).name
    copied=BASE/"inputs/lab90"/name
    raw=copied.read_bytes()
    assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"]
    current=file_record(ROOT/row["path"])
    if current!=row:
        assert name in {"test_retrieval.py","README.md"}
        post_run_updates.append({"current":current,"saved_run_source":row})
if post_run_updates:
    check=read(ROOT/"research/application-rerank-test-evidence-check.json")
    assert check["status"]=="optional_evidence_persistence_passed" and check["model_assertions_AST_unchanged"]
    assert check["current_test_sha256"]==file_record(LAB/"test_retrieval.py")["sha256"]
    assert not check["model_loading_or_forward"]
report=read(BASE/"report.json")
assert all(not value for value in report["loading_info"].values())
assert not report["training"] and not report["dense_model_rerun"]
for row in report["artifacts"]:
    raw=(BASE/row["path"]).read_bytes()
    assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"]
freeze=read(ROOT/"research/application-rerank-fixtures-freeze-v1.json")
for row in freeze["files"]:
    assert file_record(ROOT/row["path"])==row
for row in read(LAB/"upstream-bindings.json")["bindings"]:
    original=(ROOT/row["path"]).read_bytes()
    assert (BASE/"inputs/upstream"/row["path"]).read_bytes()==original
    assert len(original)==row["bytes"] and hashlib.sha256(original).hexdigest()==row["sha256"]
for p in LAB.iterdir():
    if p.is_file() and p.name not in {"test_retrieval.py","README.md"}:
        assert (BASE/"inputs/lab90"/p.name).read_bytes()==p.read_bytes()

config=read(LAB/"config.json")
assert report["pipeline_id"]==identity(config)==freeze["pipeline_id"]
recipe=identity({k:config[k] for k in ["model","runtime","execution","pair_recipe"]})
assert recipe==report["recipe_id"]
pair_entries={}
tokens_checked=0
literal_pad_positions=0
truncated=0
for p in sorted((BASE/"pairs").glob("*.json")):
    r=read(p);t=r["trace"]
    assert r["pair_id"]==p.stem==identity({"recipe_id":recipe,"query":t["query"],"document":t["document"]})
    assert math.isfinite(r["logit"]) and t["recipe_id"]==recipe
    assert len(t["tokens"])==t["kept_length"]<=512 and len(t["full_tokens"])==t["full_length"]
    assert t["document_tokens_removed"]==t["full_length"]-t["kept_length"] and t["query_tokens_removed"]==0
    truncated+=t["truncated"]
    for key in ["tokens","full_tokens"]:
        for i,row in enumerate(t[key]):
            assert row["position"]==i and row["attention_mask"]==1 and row["token_type_id"]==0
            if row["sequence_id"] is not None:
                raw_text=t["query" if row["sequence_id"]==0 else "document"]
                a,b=row["native_offset"]
                assert 0<=a<=b<=len(raw_text) and raw_text[a:b]==row["raw_slice_at_native_offset"]
            tokens_checked+=1
    for sid in [0,1]:
        full=[(r["id"],r["native_offset"]) for r in t["full_tokens"] if r["sequence_id"]==sid]
        kept=[(r["id"],r["native_offset"]) for r in t["tokens"] if r["sequence_id"]==sid]
        assert kept==(full if sid==0 else full[:len(kept)])
    n=t["kept_length"];b=r["batch"]
    assert b["input_ids"][:n]==t["encoding"]["input_ids"]
    assert b["attention_mask"]==[1]*n+[0]*(b["padded_length"]-n)
    expected_positions=[];seen=0
    for i,tid in enumerate(b["input_ids"]):
        if tid==1:
            expected_positions.append(1)
            if b["attention_mask"][i]:
                literal_pad_positions+=1
        else:
            seen+=1;expected_positions.append(seen+1)
    assert b["native_position_ids"]==expected_positions
    assert max(expected_positions)<=513
    pair_entries[p.stem]=r
assert len(pair_entries)==report["saved_pairs"]==report["stats"]["scored_pairs"]

source_manifest=read(ROOT/"labs/87-traceable-index/source-manifest.json")["sources"]
source_by_key={identity(e["source"]):e for e in source_manifest}
toy=read(LAB/"corpus.json")
actors=read(LAB/"actors.json")["actors"]
requests=read(LAB/"requests.json")
expected=read(LAB/"expectations.json")
outcomes=Counter()
source_parts_checked=0
score_references=0
projections=[]
for req,logged in zip(requests,report["requests"],strict=True):
    result=read(BASE/logged["path"])
    assert result["request"]==req and result["status"]==logged["status"]
    outcomes[result["status"]]+=1
    if result["status"]=="rejected":
        assert result["code"]==expected["request_rejections"][req["request_id"]]
        assert result["state_before"]==result["state_after"]
        continue
    view=result["common_view"];by_id={r["doc_id"]:r for r in view["candidates"]}
    assert identity(view["descriptor"])==view["view_id"]==req["dense_view_id"]
    if req["source_key"].startswith("toy/"):
        groups=set(actors[req["actor_id"]]["groups"])
        allowed={d["doc_id"] for d in toy["documents"] if groups.intersection(d["allow_groups"])}
        assert set(by_id)==allowed
    assert result["current_view_rechecked"]
    routes=result["routes"];fused=result["fusion"]
    assert routes["lexical"]==[r["doc_id"] for r in result["lexical"]["response"]["top"]]
    assert routes["dense"]==[r["doc_id"] for r in result["dense_saved"]["all_scores"][:req["dense_k"]]]
    assert all(len(values)==len(set(values)) for values in routes.values())
    union=set(routes["lexical"])|set(routes["dense"])
    assert union<=(set(by_id))
    totals={d:sum((Fraction(1,req["rrf_c"]+ids.index(d)+1) for ids in routes.values() if d in ids),Fraction()) for d in union}
    ordered=sorted(totals,key=lambda d:(-totals[d],d))
    assert [r["doc_id"] for r in fused]==ordered
    for r in fused:
        assert Fraction(r["fraction"])==totals[r["doc_id"]] and r["score"]==float(totals[r["doc_id"]])
        assert sum((Fraction(p["fraction"]) for p in r["contributions"]),Fraction())==totals[r["doc_id"]]
    assert result["rerank_pool"]==fused[:req["pool_k"]]
    assert result["not_sent_to_reranker"]==fused[req["pool_k"]:]
    reranked=result["reranked"]
    assert set(r["doc_id"] for r in reranked)==set(r["doc_id"] for r in result["rerank_pool"])
    assert reranked==sorted(reranked,key=lambda r:(-r["logit"],r["doc_id"]))
    assert result["final"]==reranked[:req["return_k"]]
    for row in reranked:
        pair=pair_entries[row["pair_id"]];current=by_id[row["doc_id"]]
        assert row["logit"]==pair["logit"] and pair["trace"]["query"]==req["query"]
        assert pair["trace"]["document"]==current["search_text"]
        assert row["record_sha256"]==current["record_sha256"] and row["source"]==current["provenance"]
        assert "".join(part["text"] for part in row["source_parts"])==current["search_text"]
        for part in row["source_parts"]:
            if part["kind"]=="synthetic_separator":
                assert part["text"]=="\n"
            elif part["kind"]=="toy_text":
                a,b=part["codepoints"];c,d=part["utf8_text_bytes"]
                assert current["search_text"][a:b]==part["text"]
                assert current["search_text"].encode()[c:d].decode()==part["text"]
            else:
                entry=source_by_key[identity(part["source"])]
                raw=(ROOT/"labs/87-traceable-index/sources"/entry["path"]).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==part["raw_sha256"]
                a,b=part["raw_bytes"];c,d=part["codepoints"]
                normalize=lambda s:s.replace("\r\n","\n").replace("\r","\n")
                assert normalize(raw[a:b].decode("utf-8"))==part["text"]
                assert normalize(raw.decode("utf-8"))[c:d]==part["text"]
            source_parts_checked+=1
        score_references+=1
    projections.append({"id":req["request_id"],"routes":routes,"pool":[r["doc_id"] for r in result["rerank_pool"]],
                        "final":[{"doc_id":r["doc_id"],"logit":r["logit"]} for r in result["final"]]})
assert outcomes=={"ok":27,"no_candidates":5,"rejected":3}
invalid=read(BASE/"invalid-results.json")
fixtures=read(LAB/"invalid-inputs.json")
assert len(invalid)==len(fixtures)==47
for r,f in zip(invalid,fixtures,strict=True):
    assert r["id"]==f["id"] and r["payload"]==f["payload"] and r["code"]==f["expected"] and r["before"]==r["after"]
diagnostics=read(BASE/"pair-diagnostics.json")
assert len(diagnostics)==6
long=pair_entries[next(r["pair_id"] for r in diagnostics if r["id"]=="truncated-negative-tail")]["trace"]
assert long["truncated"] and long["document"].endswith("否")
assert not any("否" in r["raw_slice_at_native_offset"] for r in long["tokens"] if r["sequence_id"]==1)
result={"date":"2026-10-06","status":"saved_CPU_results_and_source_contracts_checked",
        "scope":"No model/tokenizer rerun; artifact identities, frozen inputs, Fraction fusion, token ranges/masks/native positions, score links and original source ranges.",
        "report":file_record(BASE/"report.json"),"artifacts_checked":len(report["artifacts"]),"requests":len(requests),
        "outcomes":dict(outcomes),"saved_pairs":len(pair_entries),"pair_token_rows_checked":tokens_checked,
        "truncated_pairs":truncated,"literal_pad_active_positions":literal_pad_positions,
        "request_score_references_checked":score_references,"source_parts_checked":source_parts_checked,
        "invalid_cases":len(invalid),"diagnostic_pairs":len(diagnostics),"model_quality_guarantee":False,
        "independent_review":"not_performed","post_run_nonruntime_updates":post_run_updates,"projections":projections}
output=ROOT/(sys.argv[1] if len(sys.argv)>1 else "research/application-rerank-lab-validation.json")
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(result,stream,ensure_ascii=False,indent=2);stream.write("\n")
print(json.dumps({k:v for k,v in result.items() if k not in ["projections","report"]},ensure_ascii=False,indent=2))
