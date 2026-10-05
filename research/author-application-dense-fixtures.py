"""Author original complete Lab89 inputs before the model/retriever implementation exists."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/89-retrieval-vectors"
assert not LAB.exists(), "Do not replace frozen inputs"
LAB.mkdir()


def read(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def identity(x):
    return hashlib.sha256(canonical(x)).hexdigest()


def put(name, x):
    (LAB / name).write_bytes((json.dumps(x, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


runtime = read("research/manifests/application-dense-runtime.json")
tokenizer = read("research/results/application-dense-tokenizer-v2.json")
weight = runtime["weight_acquisition"]
bindings = [dict(row) for row in tokenizer["tokenizer_sources"]]
bindings.append({k: weight[k] for k in ["path", "bytes", "sha256"]})
config = {
    "schema_version": "dense-encoder-config-v1",
    "model": {"id": "BAAI/bge-small-zh-v1.5", "revision": weight["commit"],
              "directory": ".references/application-dense-sources/bge-small-zh-v1.5", "dimension": 512,
              "file_bindings": bindings},
    "runtime": tokenizer["versions"],
    "execution": {"device": "cpu", "dtype": "float32", "attention": "eager", "threads": 2,
                  "batch_size": 4, "eval": True, "inference_mode": True, "seed": 0},
    "limits": {"max_text_codepoints": 4096, "max_documents": 1024, "max_top_k": 1024},
    "validation": {"minimum_norm": 1e-12, "unit_norm_tolerance": 1e-5,
                   "batch_unit_atol": 1e-5, "batch_raw_atol": 1e-4, "dot_crosscheck_atol": 1e-12},
    "loading": {"missing_keys": [], "allowed_unexpected_keys": ["embeddings.position_ids"],
                "require_position_ids_arange_512": True}
}
main = {"name": "bge-cls-preserve-v1", "query_prefix": "为这个句子生成表示以用于检索相关文章：",
        "document_prefix": "", "text_transform": "none", "do_lower_case": False,
        "padding_side": "right", "truncation_side": "right", "max_length": 512,
        "pooling": "cls", "normalization": "l2"}
profiles = {"main": main}
for name, changes in [
    ("no-prefix", {"name": "bge-cls-no-query-prefix-v1", "query_prefix": ""}),
    ("lowercase", {"name": "bge-cls-lowercase-v1", "text_transform": "python-lower"}),
    ("mean", {"name": "bge-masked-mean-v1", "pooling": "masked-mean"}),
    ("tiny-window", {"name": "bge-cls-length16-v1", "max_length": 16})]:
    profiles[name] = {**main, **changes}
actors = read("labs/87-traceable-index/profiles.json")
texts = [
    ("T01", "甲组训练记录：更新次数为8，学习率为0.1。", ["learner", "teacher"]),
    ("T02", "乙组训练记录：更新次数为80，学习率为0.1。", ["learner", "teacher"]),
    ("T03", "甲组训练计划：建议下次执行80次参数更新；这不是已经完成的次数。", ["learner", "teacher"]),
    ("T04", "丙组训练记录：没有记录更新次数，不能根据训练时长推算次数。", ["learner", "teacher"]),
    ("T05", "甲组训练记录补充：把权重调整八回后停止，本次没有继续训练。", ["learner", "teacher"]),
    ("T06", "乙组排队记录：等待8分钟后取得设备使用权。", ["learner", "teacher"]),
    ("T07", "术语说明：学习率是这份梯度下降实验中乘在梯度前的系数。更新次数记录执行了多少轮参数更新。", ["learner", "teacher"]),
    ("T08", "设备标签：GPU用于标记本实验可选的图形处理器；当前记录没有吞吐测量。", ["learner", "teacher"]),
    ("T09", "模型代码示例：原文字面包含[PAD]与[MASK]，这里不是在执行掩码预测。", ["learner", "teacher"]),
    ("T10", "甲组训练记录：更新次数为8，学习率为0.1。", ["teacher"]),
    ("T11", "甲组助教记录：内部复核用的答题提示，仅供教师查看。", ["teacher"]),
    ("T12", " \t\n", ["learner", "teacher"]),
    ("T13", "\u0000", ["learner", "teacher"]),
    ("T14", "甲" * 511 + "否", ["learner", "teacher"]),
]
corpus = {"schema_version": "dense-toy-corpus-v1", "collection_id": "dense-study-demo",
          "revision": "v1", "documents": [{"doc_id": i, "revision": "v1", "text": t, "allow_groups": g}
                                          for i,t,g in texts]}
queries = [
    ("Q01", "甲组的权重一共调了几轮？", ["T01", "T05", "T10"], "已完成8次；T03只是下次计划，T02属于乙组。"),
    ("Q02", "甲组下次计划把参数改几轮？", ["T03"], "计划80次，不是已完成次数。"),
    ("Q03", "丙组到底完成了几次更新？", ["T04"], "没有记录，不能给出具体次数。"),
    ("Q04", "甲组实际更新时，梯度前面乘的系数是多少？", ["T01", "T10"], "0.1；T07只有术语定义，不单独支持甲组数值。"),
    ("Q05", "乙组等待多久才拿到设备？", ["T06"], "8分钟，与80次更新不同。"),
    ("Q06", "哪份设备说明提到了GPU，而且没测吞吐？", ["T08"], "GPU大小写与UNK边界另做对照。"),
    ("Q07", "哪条文字原样提到了[PAD]和[MASK]？", ["T09"], "是原文字面符号，不执行MLM。"),
    ("Q08", "怎样把番茄切成薄片？", [], "库中没有支持答案的材料；top-k仍可能有结果。"),
    ("Q09", " \t\n", [], "empty_query，在加前缀前拒绝空问题。"),
    ("Q10", "\u0000", [], "no_content_tokens，normalizer移除了内容。"),
    ("Q11", "甲" * 511 + "否", [], "仅观察截断，不设语义金答案。"),
    ("Q12", "[PAD]", [], "有效内容中的字面特殊符号，不伪造padding mask。"),
]
put("config.json", config)
put("encoder-profiles.json", profiles)
put("actors.json", actors)
put("corpus.json", corpus)
put("queries.json", [{"id": i, "text": t, "supporting_documents_before_acl": s,
                       "author_interpretation": d, "not_a_required_model_rank": True} for i,t,s,d in queries])

token_cases = read("research/inputs/application-dense-tokenizer-probe-v1.json")
token_cases["texts"].extend([
    {"id": "real-wordpiece-suffix", "role": "document", "text": "gpuing"},
    {"id": "only-nul", "role": "document", "text": "\u0000"},
])
put("tokenizer-cases.json", token_cases)
upstream = read("labs/88-lexical-retrieval/lab87-inputs.json")
for source in read("labs/87-traceable-index/source-manifest.json")["sources"]:
    path = "labs/87-traceable-index/sources/" + source["path"]
    raw = (ROOT / path).read_bytes()
    assert len(raw) == source["raw_bytes"] and hashlib.sha256(raw).hexdigest() == source["raw_sha256"]
    if not any(row["path"] == path for row in upstream["bindings"]):
        upstream["bindings"].append({"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
put("lab87-inputs.json", upstream)
put("geometry.json", read("research/inputs/application-dense-geometry-v1.json"))

# IDs below are mechanically derived from the written contract, never from model output.
def space(profile):
    return identity({"schema_version": "dense-space-v1", "model_id": config["model"]["id"],
                     "model_revision": config["model"]["revision"],
                     "model_files": [{k:v for k,v in row.items() if k!="path"} for row in bindings],
                     "runtime": config["runtime"], "execution": config["execution"], "profile": profile})


index_id = identity(corpus)
policy_id = identity([{"doc_id": row["doc_id"], "allow_groups": row["allow_groups"]}
                      for row in sorted(corpus["documents"], key=lambda x:x["doc_id"])])


def view(actor, profile):
    groups = set(actors["actors"][actor]["groups"])
    allowed = sorted([d for d in corpus["documents"] if groups.intersection(d["allow_groups"])], key=lambda x:x["doc_id"])
    return identity({"schema_version": "dense-view-v1", "index_id": index_id, "policy_id": policy_id,
                     "profiles_id": identity(actors), "actor_id": actor, "space_id": space(profile),
                     "candidates": [{"doc_id": d["doc_id"], "record_sha256": identity(d),
                                     "text_sha256": hashlib.sha256(d["text"].encode()).hexdigest()} for d in allowed]})


requests = []
for actor in ["learner", "teacher", "visitor"]:
    chosen = queries if actor == "learner" else queries[:1]
    for qid, text, _, _ in chosen:
        requests.append({"id": actor+"-"+qid, "profile": "main",
                         "request": {"actor_id": actor, "query": text, "index_id": index_id,
                                     "policy_id": policy_id, "space_id": space(main),
                                     "view_id": view(actor, main), "top_k": 4}})
for p in ["no-prefix", "lowercase", "mean"]:
    for qid, text, _, _ in [queries[0], queries[3], queries[5]]:
        requests.append({"id": p+"-"+qid, "profile": p, "request": {
            "actor_id": "learner", "query": text, "index_id": index_id, "policy_id": policy_id,
            "space_id": space(profiles[p]), "view_id": view("learner", profiles[p]), "top_k": 4}})
requests.append({"id": "tiny-query-empty", "profile": "tiny-window", "request": {
    "actor_id": "learner", "query": queries[0][1], "index_id": index_id, "policy_id": policy_id,
    "space_id": space(profiles["tiny-window"]), "view_id": view("learner", profiles["tiny-window"]), "top_k": 4}})
put("requests.json", requests)

invalid = []
base = requests[0]["request"]
def req_case(name, changes, expected, drop=None):
    payload = {**base, **changes}
    if drop:
        del payload[drop]
    invalid.append({"id": name, "kind": "request", "payload": payload, "expected_error": expected})


for k in base:
    req_case("missing-"+k, {}, "invalid_request", k)
req_case("extra-field", {"debug": True}, "invalid_request")
for name, value in [("bool", True), ("zero", 0), ("negative", -1), ("float", 1.5), ("string", "4"), ("huge", 10**400)]:
    req_case("topk-"+name, {"top_k": value}, "invalid_top_k")
req_case("query-null", {"query": None}, "invalid_query")
req_case("query-surrogate", {"query": "\ud800"}, "invalid_query")
req_case("query-too-long", {"query": "甲"*4097}, "query_too_long")
req_case("unknown-actor", {"actor_id": "outsider"}, "unknown_actor")
req_case("stale-index", {"index_id": "0"*64}, "stale_index")
req_case("stale-policy", {"policy_id": "0"*64}, "stale_index")
req_case("other-space-same-dimension", {"space_id": space(profiles["lowercase"])}, "stale_space")
req_case("stale-view", {"view_id": "0"*64}, "stale_view")
req_case("empty-query-stale-space", {"query": "", "space_id": "0"*64}, "stale_space")
for name, mutation, error in [
    ("duplicate-doc", lambda d:d["documents"].append(copy.deepcopy(d["documents"][0])), "duplicate_document"),
    ("unknown-group", lambda d:d["documents"][0].update(allow_groups=["outsider"]), "invalid_access"),
    ("nonstring-document", lambda d:d["documents"][0].update(text=None), "invalid_document")]:
    snapshot = copy.deepcopy(corpus); mutation(snapshot)
    invalid.append({"id": name, "kind": "corpus", "payload": snapshot, "expected_error": error})
for name, value, error in [
    ("zero-vector", [0,0], "zero_vector"), ("wrong-dimension", [1], "dimension_mismatch"),
    ("nan-vector", ["@nan",1], "nonfinite_vector"), ("inf-vector", ["@inf",1], "nonfinite_vector"),
    ("bool-vector", [True,1], "invalid_vector")]:
    invalid.append({"id": name, "kind": "vector", "payload": {"vector": value, "dimension": 2},
                    "expected_error": error})
invalid.extend([
    {"id": "allzero-mask", "kind": "mask", "payload": {"mask": [0,0], "length": 2}, "expected_error": "empty_mask"},
    {"id": "mask-length", "kind": "mask", "payload": {"mask": [1], "length": 2}, "expected_error": "invalid_mask"},
    {"id": "mask-nonbinary", "kind": "mask", "payload": {"mask": [1,2], "length": 2}, "expected_error": "invalid_mask"},
    {"id": "offset-outside", "kind": "offset", "payload": {"text": "甲乙", "offset": [0,3]}, "expected_error": "invalid_offset"},
    {"id": "offset-reversed", "kind": "offset", "payload": {"text": "甲乙", "offset": [2,1]}, "expected_error": "invalid_offset"},
    {"id": "duplicate-json-key", "kind": "json", "payload": '{"x":1,"x":2}', "expected_error": "duplicate_json_key"},
    {"id": "json-nan", "kind": "json", "payload": '{"x":NaN}', "expected_error": "nonfinite_json"},
    {"id": "json-overflow", "kind": "json", "payload": '{"x":1e400}', "expected_error": "nonfinite_json"},
    {"id": "binding-byte-change", "kind": "binding", "payload": {"relative_path": "sample.txt", "expected_text": "甲", "actual_text": "乙"}, "expected_error": "binding_mismatch"}
])
# Surrogates must remain escaped in the frozen JSON file.
(LAB / "invalid-inputs.json").write_bytes((json.dumps(invalid, ensure_ascii=True, indent=2, allow_nan=False)+"\n").encode())
put("expectations.json", {
    "scope": "Human/math/input-contract expectations; never an input to the encoding/scoring core.",
    "space_ids": {name:space(p) for name,p in profiles.items()}, "toy_index_id": index_id,
    "toy_policy_id": policy_id, "toy_view_ids": {a:view(a,main) for a in actors["actors"]},
    "allowed_counts": {"learner":12, "teacher":14, "visitor":0},
    "excluded_documents": {"T12":"blank", "T13":"no_content_tokens"},
    "main_empty_statuses": {"learner-Q09":"empty_query", "learner-Q10":"no_content_tokens",
                            "visitor-Q01":"no_searchable_documents", "tiny-query-empty":"query_truncated_empty"},
    "duplicate_text_pair": ["T01","T10"], "real_wordpiece_suffix_ids": [101,9483,8221,102],
    "support_labels_are_not_rank_gates": True, "invalid_count": len(invalid)
})
print(json.dumps({"documents":len(texts),"queries":len(queries),"requests":len(requests),
                  "invalid_inputs":len(invalid),"Lab87_bindings":len(upstream["bindings"]),
                  "model_run":False,"implementation_exists":(LAB/"retrieval.py").exists()},ensure_ascii=False))
