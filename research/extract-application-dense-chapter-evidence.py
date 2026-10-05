"""Project selected saved results into complete, compact teaching objects; no model execution."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"labs/89-retrieval-vectors/results/reference-v1"
report_raw = (BASE/"report.json").read_bytes()
report = json.loads(report_raw)
manifest = {row["path"]:row for row in report["artifacts"]}
inspected = set()


def saved(relative):
    raw = (BASE/relative).read_bytes()
    item = manifest[relative]
    assert len(raw)==item["bytes"] and hashlib.sha256(raw).hexdigest()==item["sha256"]
    inspected.add(relative)
    return json.loads(raw)


corpus = saved("inputs/corpus.json")
text_by_id = {row["doc_id"]:row["text"] for row in corpus["documents"]}
main = saved("toy/learner-Q01.json")
no_support = saved("toy/learner-Q08.json")
profiles = saved("inputs/encoder-profiles.json")


def projection(response, profile):
    return {"query":response["request"]["query"],"profile":profile,"status":response["status"],
            "top_k":response["request"]["top_k"],
            "ranking":[{"doc_id":r["doc_id"],"score":r["score"],"text":text_by_id[r["doc_id"]]} for r in response["ranking"]]}


comparison = []
for profile in ["main","no-prefix","lowercase","mean"]:
    for qid in ["Q01","Q04","Q06"]:
        response = saved("toy/"+("learner" if profile=="main" else profile)+"-"+qid+".json")
        comparison.append({"profile":profile,"query_id":qid,"query":response["request"]["query"],
                           "top_id":response["ranking"][0]["doc_id"],"top_score":response["ranking"][0]["score"],
                           "top_four":[r["doc_id"] for r in response["ranking"]]})
current = saved("lab87/S3-learner.json")
first = current["ranking"][0]
encoding_path = "encodings/"+first["encoding_id"]+".json"
encoding = saved(encoding_path)
view = saved(current["view_path"])
token = next(t for t in encoding["trace"]["token_rows"] if t["token"]=="率")
mapping = next(x for x in view["token_source_mappings"] if x["doc_id"]==first["doc_id"])
location = next(x for x in mapping["token_sources"] if x["position"]==token["position"])
trace_projection = {"stage":"S3","source":first["provenance"]["body"]["source"],
                    "chunk_id":first["doc_id"],"encoder_input":encoding["trace"]["encoder_input"],
                    "token":{"text":token["token"],"encoder_offset":token["offset"],"source_parts":location["parts"]},
                    "raw_norm_float32":encoding["raw_norm_float32"],"unit_norm_recomputed":math.hypot(*encoding["unit_vector"]),
                    "query":current["request"]["query"],"score":first["score"],
                    "full_vector_file":"labs/89-retrieval-vectors/results/reference-v1/"+encoding_path}
long_query = saved("toy/learner-Q11.json")
long_encoding = saved("encodings/"+long_query["query_encoding_id"]+".json")
tiny = saved("toy/tiny-query-empty.json")
teacher = saved("toy/teacher-Q01.json")
twins = [r for r in teacher["all_scores"] if r["doc_id"] in {"T01","T10"}]
record = {"source_report":{"path":(BASE/"report.json").relative_to(ROOT).as_posix(),
                           "bytes":len(report_raw),"sha256":hashlib.sha256(report_raw).hexdigest()},
          "main_request":main["request"],"main_projection":projection(main,"main"),
          "no_support_projection":projection(no_support,"main"),"main_profile":profiles["main"],
          "profile_comparison":comparison,"source_trace_projection":trace_projection,
          "long_query_trace":{"full_tokens":long_encoding["trace"]["full_token_count"],
                              "kept_tokens":long_encoding["trace"]["kept_token_count"],
                              "dropped_tokens":len(long_encoding["trace"]["overflow"]),
                              "last_dropped":long_encoding["trace"]["overflow"][-1]},
          "tiny_query_trace":{"status":tiny["status"],"full_tokens":tiny["query_trace"]["full_token_count"],
                              "kept_tokens":tiny["query_trace"]["kept_token_count"],
                              "full_body_tokens":tiny["query_trace"]["full_body_tokens"],
                              "kept_body_tokens":tiny["query_trace"]["kept_body_tokens"]},
          "teacher_identical_text_rows":twins,"verified_source_artifacts":sorted(inspected),
          "scope":"Complete projections of explicitly selected fields, not complete response objects or shortened vectors."}
path = ROOT/"research/reading/application-dense-chapter-evidence.json"
assert not path.exists()
path.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode())
print(json.dumps({"inspected_artifacts":len(inspected),"main_request":record["main_request"],
                  "source_trace_projection":trace_projection,"tiny_query_trace":record["tiny_query_trace"]},
                 ensure_ascii=False,indent=2))
