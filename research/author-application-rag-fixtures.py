"""Freeze Lab91's complete offline packet/citation inputs before implementation."""
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/91-grounded-answers"
assert not LAB.exists(),"Do not overwrite an input batch"
def read(p): return json.loads((ROOT/p).read_text(encoding="utf-8"))
def sha(raw): return hashlib.sha256(raw).hexdigest()
def identity(p):
    raw=(ROOT/p).read_bytes()
    return {"path":p,"bytes":len(raw),"sha256":sha(raw)}
def dump(value):
    return json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
def write(name,value):
    with (LAB/name).open("xb") as f: f.write(dump(value).encode("utf-8"))

probe_input=read("research/reading/application-rag-tokenizer-inputs.json")
probe=read("research/results/application-rag-tokenizer-v1.json")
assert sha((ROOT/probe["input"]["path"]).read_bytes())==probe["input"]["sha256"]
main=next(c for c in probe["cases"] if c["id"]=="Q01-main")
assert main["input_tokens"]==360
config={"schema_version":"grounded-answer-config-v1","model":probe_input["model"],
 "model_files":probe_input["model_files"],
 "runtime":{**probe_input["runtime"],"jsonschema":"4.26.0","markdown-it-py":"4.2.0","mdurl":"0.1.2"},
 "tokenization":{"use_fast":True,"local_files_only":True,"trust_remote_code":False,
     "enable_thinking":False,"add_generation_prompt":True,"padding":False,"truncation":False,
     "add_special_tokens_after_render":False,"normalizer":"native NFC; preserve raw source strings"},
 "budget":probe_input["budget"],
 "packing":{"order":"source order","trial":"recount complete serialized messages for each whole candidate",
     "oversized_candidate":"exclude_and_continue","no_document_truncation":True,
     "evidence_ids":"E01 onward by original filtered candidate position; do not renumber after budget exclusions"},
 "source_scope":"Fixed saved-snapshot replay; does not implement live authentication or online index updates.",
 "quotation":{"match":"exact supplied passage Unicode string, no additional normalization; inherited LF normalization retained","occurrence_base":1,
     "overlapping_matches":True,"range":"codepoint and UTF8-byte left-closed right-open",
     "semantic_support":"independent review, never inferred from substring match"},
 "reserved_role_delimiters":["<|im_start|>","<|im_end|>","<|endoftext|>"],
 "literal_policy":"Reject reserved role delimiters in query/source strings; keep input and reason. Other literal text is data, not authorization.",
 "limits":{"query_codepoints":8192,"document_codepoints":8192,"candidate_records":32,
           "response_utf8_bytes":8192,"json_depth":64,"output_claims":8,"citations_per_claim":4},
 "generation":{"default":"authored_response_replay","weights_loaded":False,
               "model_forward":False,"paid_API":False},
 "delivery_policy":"All structurally valid replies remain needs_support_review; no automatic semantic acceptance."}
template={"version":"grounded-answer-template-v1","system":main["messages"][0]["content"],
          "user_serialization":{"ensure_ascii":False,"indent":2,"trailing_newline":False},
          "user_fields":["question","evidence"],"evidence_fields":["id","record_id","source_revision","text"]}
base="labs/90-fusion-reranking/results/reference-v1/"
report=read(base+"report.json")
bindings={r["path"]:r for r in report["artifacts"]}
saved_names=["toy-learner-Q01-main","toy-learner-Q04-main","toy-learner-Q03-main",
             "toy-learner-Q08-main","toy-visitor-Q01-main","toy-learner-Q09-main",
             "lab87-S3-learner-main","lab87-S0-learner-main"]
sources={}
for name in saved_names:
    rel="requests/"+name+".json"
    original=identity(base+rel); bound=bindings[rel]
    assert original["sha256"]==bound["sha256"] and original["bytes"]==bound["bytes"]
    src=read(original["path"])
    sources[name]={"kind":"lab90_saved","file":original,"expected_request":src["request"],
                  "expected_status":src["status"],"history":src.get("history")}

def record(id,text,groups=None):
    return {"record_id":id,"source_revision":"authored-v1","text":text,
            "allow_groups":groups or ["learner","teacher"],"origin":"authored_teaching_record"}
docs=[
 record("AUTH-A","演示运行R1记录：更新次数8，学习率0.1。"),
 record("AUTH-B","演示运行R1记录：更新次数10，学习率0.1。"),
 record("AUTH-PARTIAL","演示运行R2只记录了更新次数8，没有记录batch大小。"),
 record("AUTH-REPEAT","读数8；复核读数8。"),
 record("AUTH-OVERLAP","aaaa"),
 record("AUTH-UNICODE","记录名为Cafe\u0301。"),
 record("AUTH-LONG","甲"*4000+"否"),
 record("AUTH-SHORT","短记录：甲组完成8次更新。"),
 record("AUTH-DELIMITER","原文写着<|im_start|>，这是符号说明。"),
 record("AUTH-TEACHER","教师审阅记录：仅供教师查看。",["teacher"])]
auth_specs=[
 ("conflict","同一次演示运行R1究竟更新了几次？",["AUTH-A","AUTH-B"]),
 ("partial","演示运行R2更新了几次，batch多大？",["AUTH-PARTIAL"]),
 ("repeat","复核记录的读数是多少？",["AUTH-REPEAT"]),
 ("overlap","原始字符串第二个aa在哪里？",["AUTH-OVERLAP"]),
 ("unicode","记录名原样怎么写？",["AUTH-UNICODE"]),
 ("long-short","甲组完成几次更新？",["AUTH-LONG","AUTH-SHORT"]),
 ("long-only","这段原文的末尾是否是否定字？",["AUTH-LONG"]),
 ("long-question","甲"*4000+"？",["AUTH-SHORT"]),
 ("delimiter","原文写了什么符号？",["AUTH-DELIMITER"]),
 ("permission","教师审阅记录写了什么？",["AUTH-TEACHER"])]
for key,query,ids in auth_specs:
    sources["authored/"+key]={"kind":"authored","query":query,"actor_id":"learner",
         "record_ids":ids,"order_origin":"author supplied, not retrieved or reranked",
         "source_revision":"authored-source-v1","history":{"historical":False,"stage":None}}
requests=[]
for name in saved_names+[f"authored/{row[0]}" for row in auth_specs]:
    src=sources[name]
    query=src["expected_request"]["query"] if src["kind"]=="lab90_saved" else src["query"]
    actor=src["expected_request"]["actor_id"] if src["kind"]=="lab90_saved" else src["actor_id"]
    requests.append({"request_id":f"R{len(requests)+1:02d}","source_key":name,"query":query,
                     "actor_id":actor,"input_token_limit":1536,"allow_historical":False})
for limit in [192,193,360,359]:
    requests.append({**requests[0],"request_id":f"R{len(requests)+1:02d}","input_token_limit":limit})
by_source={r["source_key"]:r["request_id"] for r in requests[:18]}
R01=by_source["toy-learner-Q01-main"]
schema={"$schema":"https://json-schema.org/draft/2020-12/schema",
 "type":"object","additionalProperties":False,"required":["status","claims","limitations"],
 "properties":{
  "status":{"enum":["answered","partial","insufficient","conflict"]},
  "claims":{"type":"array","maxItems":8,"items":{"type":"object","additionalProperties":False,
    "required":["text","citations"],"properties":{"text":{"type":"string","minLength":1,"maxLength":600},
    "citations":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"object","additionalProperties":False,
      "required":["evidence_id","quote","occurrence"],"properties":{
       "evidence_id":{"type":"string","pattern":"^E[0-9]{2}$"},
       "quote":{"type":"string","minLength":1,"maxLength":512},
       "occurrence":{"type":"integer","minimum":1,"maximum":64}}}}}}},
  "limitations":{"type":"array","maxItems":8,"items":{"type":"string","minLength":1,"maxLength":600}}},
 "allOf":[
  {"if":{"properties":{"status":{"enum":["answered","partial","conflict"]}}},
   "then":{"properties":{"claims":{"minItems":1}}}},
  {"if":{"properties":{"status":{"enum":["partial","insufficient","conflict"]}}},
   "then":{"properties":{"limitations":{"minItems":1}}}}]}
def citation(eid,quote,occurrence=1):
    return {"evidence_id":eid,"quote":quote,"occurrence":occurrence}
def answer(text,refs=None,status="answered",limitations=None):
    return {"status":status,"claims":[{"text":text,"citations":refs or []}] if text is not None else [],
            "limitations":limitations or []}
good=answer("甲组共调整8次。",[citation("E01","把权重调整八回后停止")])
fixtures=[]
expectations=[]
def add(name,request_id,payload=None,event="stop",expected="needs_support_review",note="",raw=None,bind=None):
    fid=f"F{len(fixtures)+1:02d}"
    fixtures.append({"fixture_id":fid,"name":name,"origin":"authored_response_fixture",
                     "request_id":request_id,"envelope_request_id":bind or request_id,
                     "event":event,"raw_response":raw if raw is not None else
                     (json.dumps(payload,ensure_ascii=False,separators=(",",":")) if payload is not None else "")})
    expectations.append({"fixture_id":fid,"expected_mechanical_status":expected,
                         "author_observation":note,"semantic_score":"not_computed",
                         "not_used_by_packet_or_response_processing":True})
add("supported_count",R01,good,note="T05支持8次；机械通过仍须核完整任务。")
add("plan_misread_as_completed",R01,answer("甲组已完成80次更新。",[citation("E03","建议下次执行80次参数更新")]),
    note="原样引文与ID可定位，却把计划当实际；程序不得伪称自动识破语义。")
add("definition_not_actual_value","R02",answer("甲组实际学习率为0.1。",[citation("E01","学习率是这份梯度下降实验中乘在梯度前的系数")]),
    note="T07是定义；引文不提供甲组数值。")
add("actual_learning_rate","R02",answer("甲组实际学习率为0.1。",[citation("E02","学习率为0.1")]))
add("unknown_count_with_evidence","R03",answer("丙组记录没有给出更新次数。",[citation("E01","没有记录更新次数，不能根据训练时长推算次数")],
    status="insufficient",limitations=["不能据现有资料确定具体次数。"]),note="不足状态也可以引用解释不足的原文。")
add("nonempty_but_no_tomato_support","R04",answer(None,status="insufficient",limitations=["所给资料没有说明番茄切片方法。"]))
for rid,expected,name in [("R05","no_visible_evidence","visitor_empty"),
                          ("R06","retrieval_rejected","rejected_original_query"),
                          ("R08","historical_source","old_snapshot"),
                          ("R15","empty_after_budget","all_material_over_budget"),
                          ("R16","base_input_over_budget","query_alone_over_budget"),
                          ("R17","reserved_role_delimiter","literal_role_delimiter"),
                          ("R18","no_visible_evidence","author_role_filter"),
                          ("R19","base_input_over_budget","boundary_192"),
                          ("R20","empty_after_budget","boundary_193")]:
    add(name,rid,event="not_requested",expected=expected,note="该状态下没有请求生成；空字符串不是模型拒答。")
add("source_byte_trace","R07",answer("新增说明记录学习率为0.1。",[citation("E01","C01的新修订把学习率记为0.1。")]),
    note="原查询仍是学习率；引文需回到ADDED原件，不冒称换问题后的实测召回。")
conflict={"status":"conflict","claims":[
    {"text":"一份演示记录写更新8次。","citations":[citation("E01","更新次数8")]},
    {"text":"另一份同次演示记录写更新10次。","citations":[citation("E02","更新次数10")]}],
    "limitations":["两份R1记录冲突，不能据此确定一个实际次数。"]}
add("two_conflicting_records","R09",conflict,note="保留两份来源；不按排名消除矛盾。")
add("partial_known_and_unknown","R10",answer("R2记录更新8次。",[citation("E01","更新次数8")],
    status="partial",limitations=["没有batch大小记录。"]))
add("partial_support_false_batch","R10",answer("R2更新8次且batch为32。",[citation("E01","更新次数8")]),
    note="引文只支持半句，不支持batch32。")
repeat=answer("复核读数为8。",[citation("E01","读数8",2)])
add("second_occurrence","R11",repeat,note="第二处精确码点范围[6,9)，原文长度10。")
bad=copy.deepcopy(repeat); bad["claims"][0]["citations"][0]["occurrence"]=3
add("missing_occurrence","R11",bad,expected="citation_rejected")
bad=copy.deepcopy(repeat); bad["claims"][0]["citations"][0]["occurrence"]=0
add("zero_occurrence","R11",bad,expected="schema_rejected")
bad=copy.deepcopy(repeat); bad["claims"][0]["citations"][0]["occurrence"]=True
add("boolean_occurrence","R11",bad,expected="schema_rejected")
add("overlapping_occurrence","R12",answer("第二个aa从第二个字符开始。",[citation("E01","aa",2)]),
    note="重叠计次，码点范围[1,3)。")
add("decomposed_exact_quote","R13",answer("记录名写作Cafe\u0301。",[citation("E01","Cafe\u0301")]))
add("normalized_not_verbatim_quote","R13",answer("记录名写作Café。",[citation("E01","Café")]),
    expected="citation_rejected",note="NFC等价不等于本合同的原文逐字匹配；不是语义错误结论。")
add("skip_oversized_then_keep_short","R14",answer("短记录说甲组完成8次。",[citation("E02","甲组完成8次更新")]),
    note="第一条未入包，后续短条保留原编号E02。")
add("exact_budget_360","R21",good)
add("one_token_less_excludes_last","R22",answer("甲组已完成80次更新。",[citation("E03","建议下次执行80次参数更新")]),
    expected="citation_rejected",note="预算少一token，完整第三条不入包；需实际计数验证。")
bad=copy.deepcopy(good); bad["claims"][0]["citations"][0]["quote"]=""
add("empty_quote",R01,bad,expected="schema_rejected")
bad=copy.deepcopy(good); bad["claims"][0]["citations"][0]["evidence_id"]="E99"
add("unseen_local_id",R01,bad,expected="citation_rejected")
bad=copy.deepcopy(good); bad["claims"][0]["citations"][0]["evidence_id"]="T01"
add("record_id_is_not_local_citation_id",R01,bad,expected="schema_rejected",
    note="T01确实存在于允许库，却未入本次最终三条；也不是合法局部引用编号。")
add("missing_citations",R01,answer("甲组共调整8次。",[]),expected="schema_rejected")
add("wrong_packet_envelope",R01,good,bind="R02",expected="response_binding_rejected")
add("duplicate_json_key",R01,raw='{"status":"answered","status":"insufficient","claims":[],"limitations":["未知"]}',expected="duplicate_keys_rejected")
add("NaN",R01,raw='{"status":"answered","claims":[],"limitations":[NaN]}',expected="json_syntax_rejected")
add("infinite_float",R01,raw='{"status":"answered","claims":[],"limitations":[1e400]}',expected="finite_numbers_rejected")
bad=copy.deepcopy(good); bad["extra"]=1
add("extra_field",R01,bad,expected="schema_rejected")
add("surrogate_escape",R01,raw='{"status":"insufficient","claims":[],"limitations":["\\ud800"]}',expected="unicode_rejected")
add("markdown_wrapper",R01,raw="```json\n"+json.dumps(good,ensure_ascii=False)+"\n```",expected="json_syntax_rejected")
add("two_json_objects",R01,raw=json.dumps(good,ensure_ascii=False)+json.dumps(good,ensure_ascii=False),expected="json_syntax_rejected")
add("completed_object_but_length",R01,good,event="length",expected="incomplete")
add("refusal_event",R01,event="refusal",raw="无法按这次请求提供回答。",expected="refused")
add("service_error_event",R01,event="service_error",raw='{"error":"authored service error"}',expected="service_error")
add("missing_terminal_event",R01,event="incomplete",raw='{"status":"answered","claims":[',expected="incomplete")
add("too_large_raw_response",R01,raw="a"*8193,expected="response_input_rejected")
add("too_deep_json",R01,raw="["*65+"0"+"]"*65,expected="json_depth_rejected")
add("blank_claim_text",R01,answer(" \t",[citation("E01","把权重调整八回后停止")]),expected="business_rejected")
add("answered_without_claims",R01,answer(None),expected="schema_rejected")
add("insufficient_without_limitation",R01,answer(None,status="insufficient"),expected="schema_rejected")
add("evidence_quotes_can_span_parts","R07",answer("材料标题和正文属于新增说明。",
    [citation("E01","# 新增说明\n\nC01的新修订")]),
    note="跨标题/合成分隔/正文须逐part定位，合成段不捏造原件坐标。")

invalid=[
 {"id":"I01","kind":"request_patch","base_request":"R01","patch":{"actor_id":"teacher"},"expected":"source_request_mismatch"},
 {"id":"I02","kind":"request_patch","base_request":"R01","patch":{"query":"乙组等待多久？"},"expected":"source_request_mismatch"},
 {"id":"I03","kind":"request_patch","base_request":"R01","patch":{"input_token_limit":1537},"expected":"invalid_budget"},
 {"id":"I04","kind":"request_patch","base_request":"R01","patch":{"input_token_limit":True},"expected":"invalid_budget"},
 {"id":"I05","kind":"request_patch","base_request":"R01","patch":{"unknown":1},"expected":"request_schema"},
 {"id":"I06","kind":"request_patch","base_request":"R01","patch":{"source_key":"missing"},"expected":"unknown_source"},
 {"id":"I07","kind":"request_patch","base_request":"R01","patch":{"allow_historical":True},"expected":"request_schema"},
 {"id":"I08","kind":"source_bytes_tamper","source":"toy-learner-Q01-main","expected":"source_hash_mismatch"},
 {"id":"I09","kind":"template_tamper","expected":"configuration_hash_mismatch"},
 {"id":"I10","kind":"model_file_binding_tamper","expected":"model_file_hash_mismatch"},
 {"id":"I11","kind":"output_already_exists","expected":"output_exists"},
 {"id":"I12","kind":"raw_invalid_utf8","raw_hex":"ff","expected":"response_input_rejected"},
 {"id":"I13","kind":"raw_bom","raw_hex":"efbbbf7b7d","expected":"response_input_rejected"},
 {"id":"I14","kind":"envelope_unknown_event","base_fixture":"F01","event":"done","expected":"response_input_rejected"},
 {"id":"I15","kind":"rendered_packet_tamper","expected":"packet_hash_mismatch"},
 {"id":"I16","kind":"source_registry_tamper","expected":"packet_hash_mismatch"}]
generation_design={"status":"design_only_not_executed",
 "model":probe_input["model"],"model_files":probe_input["model_files"],
 "weight_identity_from_previous_manifest":{"source_manifest":identity("research/manifests/inference-local-qwen-artifacts.json"),
     "filename":"model.safetensors","bytes":1503300328,
     "sha256":"f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"},
 "request_ids":["R01","R02","R03","R04","R09","R10"],
 "generation":{"max_new_tokens":512,"do_sample":False,"num_beams":1,
     "seed":0,"eos_token_ids":[151645,151643],"pad_token_id":151643,
     "return_new_tokens_only":True,"strip_or_fix_json":False,"repeat_attempts":0},
 "CPU":{"device":"cpu","dtype":"float32","threads":2,"batch_size":1,"eval":True,"inference_mode":True},
 "single_GPU":{"device":"explicitly record actual GPU","baseline_dtype":"float32",
     "alternative_dtype":"supported BF16 in a separate run, not implied equivalent",
     "timing":"synchronize device; separate loading, prefill/decode if instrumented, and host processing",
     "measure":["peak_allocated_and_reserved_memory","raw_output","exact_input_ids","stop_reason","quality_review"]},
 "multi_GPU":{"mode":"request-level independent replicas","assignment":"stable request_id sharding",
     "merge":"one complete result per original request; preserve errors, do not silently drop failed shards",
     "training":"not performed; original RAG joint training is a separate architecture/objective"},
 "scope":"Executable experiment specification only; default Lab91 replays authored responses. No weights downloaded, model benchmark, API or cloud cost."}

LAB.mkdir(parents=True)
raw_names=["index.py","location.schema.json","source-manifest.json",
           "sources/ADDED-v1.md","sources/CODE-v1.md","sources/C01-card-v2.md"]
upstream={r["path"]:r for r in read("labs/90-fusion-reranking/upstream-bindings.json")["bindings"]}
raw_bindings=[identity("labs/87-traceable-index/"+name) for name in raw_names]
for row in raw_bindings:
    assert row==upstream[row["path"]]
raw_inputs={"normalization":"Reuse fixed Lab87 normalize to preserve CR/CRLF to raw-byte mapping; no new NFC normalization.",
            "bindings":raw_bindings,"source_root":"labs/87-traceable-index/sources",
            "scope":"Only selected S3 raw originals plus manifest/normalizer/schema; historical R08 is rejected before packing."}
files={"config.json":config,"template.json":template,
       "sources.json":{"report":identity(base+"report.json"),"sources":sources},
       "source-raw-inputs.json":raw_inputs,
       "authored-corpus.json":{"origin":"authored","actors":{"learner":["learner"],"teacher":["teacher"],"visitor":[]},"records":docs},
       "requests.json":requests,"response-schema.json":schema,"expectations.json":expectations,
       "invalid-inputs.json":invalid,"generation-design.json":generation_design}
for name,value in files.items(): write(name,value)
with (LAB/"responses.jsonl").open("xb") as f:
    for fixture in fixtures:
        f.write((json.dumps(fixture,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8"))
paths=sorted(LAB.glob("*.json*"))
manifest={"date":"2026-10-06","status":"complete_input_batch_frozen_before_implementation",
 "files":[identity(p.relative_to(ROOT).as_posix()) for p in paths],
 "requests":len(requests),"authored_response_fixtures":len(fixtures),"invalid_inputs":len(invalid),
 "saved_source_requests":len(saved_names),"authored_records":len(docs),
 "input_token_limits":[r["input_token_limit"] for r in requests],
 "previous_tokenizer_probe":identity("research/results/application-rag-tokenizer-v1.json"),
 "author_script":identity("research/author-application-rag-fixtures.py"),
 "not_yet_done":["Lab91 implementation","test execution","packet construction","response checks","model generation"]}
with (ROOT/"research/application-rag-fixtures-freeze-v1.json").open("x",encoding="utf-8",newline="\n") as f:
    f.write(dump(manifest))
print(json.dumps({k:manifest[k] for k in ("status","requests","authored_response_fixtures","invalid_inputs","saved_source_requests","authored_records")},
                 ensure_ascii=False,indent=2))
