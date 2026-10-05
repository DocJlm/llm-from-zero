"""Author complete Lab90 inputs before implementing the new pipeline or model scoring."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "labs/90-fusion-reranking"
assert not (ROOT / "research/application-rerank-fixtures-freeze-v1.json").exists()
HERE.mkdir(exist_ok=True)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def identity(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def binding(path):
    raw = Path(path).read_bytes()
    return {"path": Path(path).relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if (HERE / name).exists():
        assert (HERE / name).read_bytes() == raw, "Never overwrite different fixture bytes"
        return
    with (HERE / name).open("xb") as stream:
        stream.write(raw)


old = ROOT / "labs/89-retrieval-vectors"
base = old / "results/reference-v1"
old_report = read(base / "report.json")
artifact_bindings = []
for row in old_report["artifacts"]:
    p = base / row["path"]
    got = binding(p)
    assert got["sha256"] == row["sha256"] and got["bytes"] == row["bytes"]
    artifact_bindings.append(got)
model_acq = read(ROOT / ".references/application-rerank-sources/acquisition-v1.json")
weights = read(ROOT / "research/application-rerank-weights-acquisition.json")
assert weights["status"] == "downloaded_sha_verified_not_loaded"
model_rows = [{k: row[k] for k in ["path", "bytes", "sha256"]} for row in model_acq["sources"]
              if row["name"].startswith("bge-reranker-base/") and not row["name"].endswith("README.md")]
model_rows.append({k: weights[k] for k in ["path", "bytes", "sha256"]})
old_config = read(old / "config.json")
lexical = read(ROOT / "labs/88-lexical-retrieval/config.json")
config = {
    "schema_version": "fusion-rerank-config-v1",
    "model": {"id": "BAAI/bge-reranker-base", "revision": weights["revision"],
              "directory": ".references/application-rerank-sources/bge-reranker-base",
              "file_bindings": model_rows},
    "runtime": old_config["runtime"],
    "execution": {"device": "cpu", "dtype": "float32", "attention": "eager", "threads": 2,
                  "batch_size": 4, "eval": True, "inference_mode": True, "seed": 0},
    "pair_recipe": {"version": "xlmr-pair-v1", "max_length": 512, "max_query_tokens": 64,
                    "padding_side": "right", "truncation_side": "right", "truncation": "only_second",
                    "entry": "batch_pairs_even_when_one", "empty": "reject_after_str_strip_check_only",
                    "control_characters": "reject_U0000_U001F_except_TAB_LF_CR_and_U007F",
                    "literal_special_tokens": "preserve_and_record", "position_ids": "native_input_id_pad_mask",
                    "native_offsets": "reported_ranges_not_complete_normalization_provenance", "score": "raw_single_logit"},
    "lexical": {"analyzer": lexical["analyzers"]["v1"], "scoring": lexical["scoring"]},
    "dense_space_id": read(base / "toy/learner-Q01.json")["space_id"],
    "limits": {"text_codepoints": 4096, "max_budget": 32, "max_candidates": 1024, "max_batch": 8},
    "validation": {"batch_logit_atol": 0.0002, "repeat_logit_atol": 0.000001, "saved_dot_atol": 1e-12},
    "loading": {"allow_unexpected": ["roberta.embeddings.position_ids"], "require_position_ids_arange": 514},
    "failure_policy": "stop_no_automatic_partial_route", "fusion": "exact_fraction_rrf_then_doc_id",
}
save("config.json", config)
pipeline_id = identity(config)
sources = []
for folder in ["toy", "lab87"]:
    for path in sorted((base / folder).glob("*.json")):
        if folder == "toy" and not path.name.startswith(("learner-", "teacher-", "visitor-")):
            continue
        result = read(path)
        assert result["space_id"] == config["dense_space_id"]
        key = folder + "/" + path.stem
        view = read(base / result["view_path"])["view"]
        assert view["view_id"] == result["view_id"]
        assert len(result["all_scores"]) == result["searchable_count"] or result["status"] in ("empty_query", "no_content_tokens")
        sources.append({"key": key, "corpus": "toy" if folder == "toy" else "lab87",
                        "stage": None if folder == "toy" else path.stem.split("-")[0],
                        "historical": folder == "lab87" and not path.stem.startswith("S3-"),
                        "response": binding(path), "view": binding(base / result["view_path"]),
                        "request": result["request"], "saved_status": result["status"],
                        "all_scores_count": len(result["all_scores"])})
save("saved-sources.json", sources)
upstreams = [binding(base / "report.json"), *artifact_bindings]
for p in [old / "retrieval.py", old / "config.json", old / "actors.json", old / "corpus.json",
          old / "queries.json", old / "encoder-profiles.json", old / "lab87-inputs.json",
          ROOT / "labs/88-lexical-retrieval/retrieval.py", ROOT / "labs/88-lexical-retrieval/config.json"]:
    upstreams.append(binding(p))
upstreams.extend(read(old / "lab87-inputs.json")["bindings"])
dedup = {}
for row in upstreams:
    assert row["path"] not in dedup or dedup[row["path"]] == row
    dedup[row["path"]] = row
save("upstream-bindings.json", {"bindings": sorted(dedup.values(), key=lambda r:r["path"]),
                               "scope": "Saved complete scores/encodings and original corpus/index implementation; no rerun of Lab89."})
for name in ["corpus.json", "actors.json", "queries.json", "requirements-win-cpu.lock.txt"]:
    with (HERE / name).open("xb") as stream:
        stream.write((old / name).read_bytes())

requests = []
def request(source, profile, budgets, c=60):
    src = source["request"]
    return {"request_id": source["key"].replace("/", "-") + "-" + profile, "source_key": source["key"],
            "actor_id": src["actor_id"], "query": src["query"], "index_id": src["index_id"],
            "policy_id": src["policy_id"], "dense_space_id": src["space_id"], "dense_view_id": src["view_id"],
            "pipeline_id": pipeline_id, "lexical_k": budgets[0], "dense_k": budgets[1],
            "pool_k": budgets[2], "return_k": budgets[3], "rrf_c": c}
for source in sources:
    requests.append(request(source, "main", [4, 4, 6, 3]))
by_key = {row["key"]: row for row in sources}
for key in ["toy/learner-Q01", "toy/learner-Q04", "toy/learner-Q08", "toy/teacher-Q01"]:
    requests.extend([request(by_key[key], "shallow", [1,1,2,2]), request(by_key[key], "deep", [32,32,32,4])])
requests.append(request(by_key["toy/learner-Q01"], "c0", [4,4,6,3], 0))
save("requests.json", requests)
baseline = requests[0]
assert baseline["source_key"] == "toy/learner-Q01"
invalid = []
def bad(kind, payload, expected, label):
    invalid.append({"id": label, "kind": kind, "payload": payload, "expected": expected})
for key, val, code in [
    ("actor_id","outsider","unknown_actor"), ("index_id","0"*64,"stale_index"), ("policy_id","0"*64,"stale_index"),
    ("dense_space_id","0"*64,"stale_space"), ("dense_view_id","0"*64,"stale_view"), ("pipeline_id","0"*64,"stale_pipeline"),
    ("query","甲组完成多少更新？","saved_query_mismatch"), ("source_key","../outside","unknown_source"),
    ("lexical_k",True,"invalid_budget"), ("dense_k",0,"invalid_budget"), ("pool_k",33,"invalid_budget"),
    ("return_k",-1,"invalid_budget"), ("rrf_c",True,"invalid_constant"), ("rrf_c",-1,"invalid_constant"),
    ("rrf_c",1.2,"invalid_constant"), ("query",3,"invalid_query"), ("query","\u0000","invalid_control"),
    ("query"," "*5,"empty_query"), ("query","甲"*4097,"text_too_long"), ("return_k",3.5,"invalid_budget"),
]:
    p=copy.deepcopy(baseline);p[key]=val
    bad("request",p,code,"request-"+key+"-"+str(len(invalid)+1))
p=copy.deepcopy(baseline);p.pop("query");bad("request",p,"invalid_request","request-missing-query")
p=copy.deepcopy(baseline);p["hidden"]=True;bad("request",p,"invalid_request","request-extra-field")
for source_key, code in [("toy/learner-Q09","empty_query"),("toy/learner-Q10","invalid_control"),("toy/learner-Q11","query_token_limit")]:
    bad("request",request(by_key[source_key],"invalid",[4,4,6,3]),code,source_key.replace("/","-"))
for q,d,code,label in [
    ("","材料","empty_query","empty-query"), ("问题","","empty_document","empty-document"),
    ("问题"," \t\n","empty_document","blank-document"), ("\u007f","材料","invalid_control","delete-control"),
    ("问题","材料\u0000","invalid_control","nul-document"), ("甲"*520,"材料","query_token_limit","long-query"),
    ("问题","甲"*4097,"text_too_long","long-document"), (None,"材料","invalid_query","null-query"),
]:
    bad("pair",{"query":q,"document":d},code,label)
for values, count, code, label in [
    ([1],2,"score_shape_mismatch","score-short"), ([1,2],1,"score_shape_mismatch","score-long"),
    (["@nan"],1,"nonfinite_score","score-nan"), (["@inf"],1,"nonfinite_score","score-inf"),
    ([True],1,"invalid_score","score-bool"), (["1"],1,"invalid_score","score-string"),
]:
    bad("scores",{"values":values,"count":count},code,label)
for routes,c,code,label in [
    ({"lexical":["A","A"],"dense":[]} ,60,"duplicate_candidate","duplicate-in-route"),
    ({"lexical":["A"],"dense":["B"]},-1,"invalid_constant","negative-c"),
    ({"lexical":["A"],"dense":["B"]},True,"invalid_constant","bool-c"),
    ({"lexical":["A"],"dense":None},60,"invalid_route","missing-route-not-empty"),
]:
    bad("fusion",{"routes":routes,"constant":c},code,label)
for raw, code, label in [('{"a":1,"a":2}',"duplicate_json_key","json-duplicate"),
                         ('{"a":NaN}',"nonfinite_json","json-nan"),('{"a":1e400}',"nonfinite_json","json-overflow")]:
    bad("json",raw,code,label)
bad("binding",{"relative_path":"sample.txt","actual":"x","expected":"y"},"binding_mismatch","changed-bytes")
save("invalid-inputs.json", invalid)

docs={d["doc_id"]:d["text"] for d in read(old/"corpus.json")["documents"]}
q=read(old/"queries.json")[0]["text"]
pair_cases=[{"id":"actual-"+docid,"query":q,"document":docs[docid]} for docid in ["T01","T03","T05"]]
pair_cases += [
    {"id":"truncated-negative-tail","query":"这段记录的末尾写的是不是“否”？","document":"甲"*520+"否"},
    {"id":"literal-special","query":"这段文字原样写了什么符号？","document":"原文写着<pad>和<mask>，没有执行其他操作。"},
    {"id":"unicode-offset","query":"ABC和é如何写？","document":"ＡＢＣ e\u0301 é 学习率０．１"},
]
save("pair-cases.json",pair_cases)
save("expectations.json",{
    "status":"protocol_and_arithmetic_only_not_required_model_ranking",
    "main_request_count":len(sources),"total_request_count":len(requests),"invalid_count":len(invalid),
    "request_rejections":{"toy-learner-Q09-main":"empty_query","toy-learner-Q10-main":"invalid_control","toy-learner-Q11-main":"query_token_limit"},
    "empty_actors":["visitor"],"main_Q01_allowed":12,"main_Q01_dense_searchable":10,
    "hand_fusion":{"routes":{"lexical":["T01","T02","T03"],"dense":["T05","T03","T01"]},"constant":60,
                   "order":["T01","T03","T05","T02"],"fractions":["124/3843","125/3906","1/61","1/62"]},
    "batch_comparison_pair_ids":["actual-T01","actual-T03","actual-T05"],
    "same_text_teacher_ids":["T01","T10"],"diagnostic_pair_count":len(pair_cases),
    "requirements":["All result IDs in current permitted candidates","Final IDs subset of saved rerank pool",
                    "Invalid inputs leave corpus/cache/statistics unchanged","No support labels used by scoring",
                    "All shapes/finite values and per-pair exact identities checked"]})
save("training-design.json",{
    "status":"design_only_not_executed","purpose":"Tiny plumbing/debug exercise, not generalization claim",
    "examples":[{"query_id":"Q01","positive":"T05","negative":["T03","T02"]},
                {"query_id":"Q04","positive":"T01","negative":["T07","T02"]},
                {"query_id":"Q05","positive":"T06","negative":["T02","T03"]}],
    "objective":"explicit group cross entropy over raw logits, positive at index0; never model(labels) default MSE",
    "optimizer":{"name":"AdamW","lr":0.00001,"betas":[0.9,0.999],"eps":1e-8,"weight_decay":0.01},
    "groups_per_batch":2,"batches":[["Q01","Q04"],["Q05","Q01"],["Q04","Q05"],["Q01","Q04"],["Q05","Q01"]],
    "dtype":"float32","clip_global_grad_norm":1.0,"seed":0,"max_pair_length":512,"query_limit":64,
    "evaluation":"Current tiny cases are debug/development only. New held-out queries/documents must be labeled independently for quality evaluation.",
    "resource_routes":"CPU debug, single GPU batched pairs, multiple GPUs shard by complete groups and preserve global loss normalization; no paid run authorized by this design."})
text = """# Lab90实现前输入冻结

本目录的完整JSON与锁定依赖先提交，再实现程序。主路线同一允许集合上的Lab88词法+Lab89已存完整向量分数，RRF后真正执行固定CPU交叉编码重排。没有用支持标签预设模型排名。

requests.json包含26个继承来源请求、8个浅/深对照和1个c0对照。Q09/Q10/Q11保留为明确拒绝，visitor为空集合；S0–S2为明确历史快照，S3当前。全部字段已展开，不在运行后挑选案例。

config.json固定6模型文件、32依赖、CPU FP32 eager/2threads/batch4/seed0；64 query token/512总长/only_second，空白拒绝，C0除TAB/LF/CR以及DEL拒绝，字面特殊符号原样保留并记录。query/段落都走批量pair入口。位置ID按原模型规则，不人为修改mask。raw logit排序，Fraction RRF精确和，同分doc_id。

异常矩阵完整原文包含请求身份/预算/空/长/控制字符、pair、输出shape/非有限、重复路、JSON和文件绑定；只能检查确定性合同，不要求模型正确排第一。test解释expectations/支持标签；正式评分不读取它们。training-design只是明确五步设计。

上游快照/权重不上Git，upstream-bindings和结果输入副本保留可核查SHA。旧Lab不修改、不advance、不重跑编码器。资源计时要说明向量是回读缓存；不能当在线双模型端到端服务性能。
"""
(HERE/"FIXTURES.md").write_bytes(text.encode("utf-8"))
files=[binding(p) for p in sorted(HERE.iterdir())]
freeze={"date":"2026-10-06","status":"complete_inputs_before_implementation","files":files,
        "sources":len(sources),"requests":len(requests),"invalid_cases":len(invalid),"diagnostic_pairs":len(pair_cases),
        "upstream_bound_files":len(dedup),"model_scoring_performed":False,"implementation_exists":False,
        "pipeline_id":pipeline_id}
with (ROOT/"research/application-rerank-fixtures-freeze-v1.json").open("xb") as stream:
    stream.write((json.dumps(freeze,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({k:v for k,v in freeze.items() if k!="files"},ensure_ascii=False,indent=2))
