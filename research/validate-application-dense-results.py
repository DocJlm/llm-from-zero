"""Read saved artifacts and independently recompute scores/byte slices; never rerun the encoder."""
from decimal import Decimal, localcontext
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "labs/89-retrieval-vectors/results/reference-v1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


report = read(BASE/"report.json")
assert report["status"] == "completed"
for row in report["artifacts"]:
    raw = (BASE/row["path"]).read_bytes()
    assert len(raw) == row["bytes"] and sha(raw) == row["sha256"], row["path"]
actual_files = {p.relative_to(BASE).as_posix() for p in BASE.rglob("*") if p.is_file()}
assert actual_files == {row["path"] for row in report["artifacts"]} | {"report.json"}
freeze = read(ROOT/"research/application-dense-fixtures-freeze-v1.json")
for row in freeze["files"]:
    raw = (BASE/"inputs"/Path(row["path"]).name).read_bytes()
    assert len(raw) == row["bytes"] and sha(raw) == row["sha256"]
run = read(ROOT/"research/application-dense-run-v1.json")
documentation_updates = []
for row in run["sources"]:
    # The saved README is part of the original run. Later setup prose does not rerun the encoder.
    for path in [BASE/"inputs"/Path(row["path"]).name]:
        raw = path.read_bytes()
        assert len(raw) == row["bytes"] and sha(raw) == row["sha256"]
    current = (ROOT/row["path"]).read_bytes()
    if Path(row["path"]).suffix==".py":
        assert len(current)==row["bytes"] and sha(current)==row["sha256"]
    elif sha(current)!=row["sha256"]:
        documentation_updates.append({"path":row["path"],"run_sha256":row["sha256"],
                                      "current_sha256":sha(current),"changes_do_not_modify_runtime_source":True})

encodings = {}
position_count = 0
max_norm_error = 0
for path in (BASE/"encodings").glob("*.json"):
    record = read(path)
    key = record["encoding_id"]
    trace = record["trace"]
    assert path.stem == key == sha(canon({"space_id":trace["space_id"],"role":trace["role"],"raw_text":trace["raw_text"]}))
    assert trace["status"] == "ok"
    raw,unit = record["raw_vector"],record["unit_vector"]
    assert len(raw) == len(unit) == 512
    assert all(math.isfinite(x) for x in raw+unit)
    norm_error = abs(math.hypot(*unit)-1)
    assert norm_error <= 1e-5
    max_norm_error = max(max_norm_error,norm_error)
    for token in trace["token_rows"]:
        lo,hi = token["offset"]
        assert 0<=lo<=hi<=len(trace["encoder_input"])
        assert trace["encoder_input"][lo:hi] == token["slice"]
        position_count += 1
    encodings[key] = record
assert len(encodings) == report["cache_entries"] == report["stats"]["encoded_items"]

actors = read(BASE/"inputs/actors.json")["actors"]
labels = {row["id"]:row for row in read(BASE/"inputs/queries.json")}
toy_texts = {row["doc_id"]:row["text"] for row in read(BASE/"inputs/corpus.json")["documents"]}
score_count = 0
max_decimal_difference = 0
observations = []
for summary in report["request_summaries"]:
    response = read(BASE/summary["path"])
    view_record = read(BASE/response["view_path"])
    view = view_record["view"]
    assert sha(canon(view["descriptor"])) == response["view_id"] == view["view_id"]
    ids = {row["doc_id"] for row in view["candidates"]}
    actor = response["request"]["actor_id"]
    groups = set(actors[actor]["groups"])
    for row in view["candidates"]:
        source = row["provenance"]
        allowed = source["access"]["allow_groups"] if row["source_kind"] == "lab87_chunk" else source["allow_groups"]
        assert groups.intersection(allowed)
    if response["status"] != "ok":
        assert not response["ranking"] and not response["all_scores"]
        continue
    query = encodings[response["query_encoding_id"]]
    assert query["trace"]["space_id"] == response["space_id"]
    assert query["trace"]["raw_text"] == response["request"]["query"]
    all_scores = response["all_scores"]
    assert len(all_scores) == response["searchable_count"]
    excluded = {row["doc_id"] for row in response["excluded"]}
    assert {row["doc_id"] for row in all_scores} == ids-excluded
    with localcontext() as context:
        context.prec = 80
        for row in all_scores:
            doc = encodings[row["encoding_id"]]
            assert doc["trace"]["space_id"] == response["space_id"]
            expected = float(sum(Decimal.from_float(a)*Decimal.from_float(b)
                                 for a,b in zip(query["unit_vector"],doc["unit_vector"])))
            difference = abs(expected-row["score"])
            assert difference <= 1e-12
            max_decimal_difference = max(max_decimal_difference,difference)
            score_count += 1
    assert all_scores == sorted(all_scores,key=lambda r:(-r["score"],r["doc_id"]))
    assert response["ranking"] == all_scores[:response["request"]["top_k"]]
    path = summary["path"]
    if path.startswith("toy/learner-Q"):
        qid = Path(path).stem.split("-")[-1]
        label = labels[qid]
        supports = set(label["supporting_documents_before_acl"])-{"T10","T11"}
        observations.append({"query_id":qid,"query":response["request"]["query"],
                             "human_supporting_ids_in_allowed_set":sorted(supports),
                             "interpretation":label["author_interpretation"],
                             "top":[{"doc_id":r["doc_id"],"score":r["score"],"text":toy_texts[r["doc_id"]],
                                     "supports_labeled_question":r["doc_id"] in supports} for r in response["ranking"]],
                             "not_a_quality_pass_gate":True})

source_manifest = read(ROOT/"labs/87-traceable-index/source-manifest.json")
sources = {sha(canon(row["source"])):(ROOT/"labs/87-traceable-index/sources"/row["path"]).read_bytes()
           for row in source_manifest["sources"]}
mapped_tokens,mapped_parts,transformed_views = 0,0,0
for path in (BASE/"views").glob("*.json"):
    saved = read(path)
    candidates = {r["doc_id"]:r for r in saved["view"]["candidates"]}
    for mapping in saved.get("token_source_mappings") or []:
        record = encodings[mapping["encoding_id"]]
        trace = record["trace"]
        if mapping["status"] == "transformed_text_no_direct_source_offsets":
            assert trace["raw_text"] != trace["transformed_text"]
            transformed_views += 1
            continue
        assert trace["raw_text"] == trace["transformed_text"]
        positions = {row["position"] for row in mapping["token_sources"]}
        assert positions == {row["position"] for row in trace["token_rows"] if not row["template_special"]}
        for token_mapping in mapping["token_sources"]:
            token = trace["token_rows"][token_mapping["position"]]
            assert "".join(p["text"] for p in token_mapping["parts"]) == token["slice"]
            for part in token_mapping["parts"]:
                if part["kind"] == "synthetic_separator":
                    assert part["text"] == "\n"
                elif part["kind"] == "toy_text":
                    text = candidates[mapping["doc_id"]]["search_text"]
                    lo,hi = part["codepoints"]
                    a,b = part["utf8_text_bytes"]
                    assert text[lo:hi] == text.encode()[a:b].decode() == part["text"]
                else:
                    raw = sources[sha(canon(part["source"]))]
                    assert sha(raw) == part["raw_sha256"]
                    lo,hi = part["raw_bytes"]
                    a,b = part["codepoints"]
                    norm = raw.decode().replace("\r\n","\n").replace("\r","\n")
                    assert raw[lo:hi].decode().replace("\r\n","\n").replace("\r","\n") == norm[a:b] == part["text"]
                mapped_parts += 1
            mapped_tokens += 1
invalid = read(BASE/"invalid-results.json")
assert len(invalid) == 40 and all(row["before_state"]==row["after_state"] for row in invalid)
token_cases = read(BASE/"tokenizer-results.json")
suffix = next(row for row in token_cases if row["id"]=="real-wordpiece-suffix")
assert suffix["trace"]["encoding"]["input_ids"] == [101,9483,8221,102]
result = {"status":"saved_artifacts_verified_without_model_rerun",
          "artifact_files":len(report["artifacts"]),"encodings":len(encodings),"token_positions":position_count,
          "request_count":len(report["request_summaries"]),"score_rows_decimal_checked":score_count,
          "maximum_decimal_score_difference":max_decimal_difference,"maximum_unit_norm_error":max_norm_error,
          "mapped_token_occurrences":mapped_tokens,"mapped_source_parts":mapped_parts,
          "transformed_candidate_occurrences_explicitly_unmapped":transformed_views,
          "invalid_count":len(invalid),"tokenizer_cases":len(token_cases),
          "observations":observations,"independent_review":False,"model_rerun":False}
result["documentation_updates"] = documentation_updates
result["validator_sha256"] = sha(Path(__file__).read_bytes())
path = ROOT/(sys.argv[1] if len(sys.argv)>1 else "research/application-dense-lab-validation.json")
assert not path.exists()
path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
print(json.dumps({k:v for k,v in result.items() if k!="observations"},ensure_ascii=False))
