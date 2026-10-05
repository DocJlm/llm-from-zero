"""Author Lab92 fixed inputs. No scoring, tokenizer, model, or semantic judge."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "labs/92-rag-evaluation"
assert not OUT.exists(), "Do not replace an existing input batch"
B90 = "labs/90-fusion-reranking"
B91 = "labs/91-grounded-answers"
RUN90 = B90 + "/results/reference-v1"
RUN91 = B91 + "/results/reference-v1"
bindings = {}
outputs = {}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def bind(path):
    raw = (ROOT / path).read_bytes()
    item = {"path": path, "bytes": len(raw), "sha256": digest(raw)}
    bindings[path] = item
    return copy.deepcopy(item)


def read(path):
    bind(path)
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def put(name, obj):
    assert name not in outputs
    outputs[name] = encoded(obj)


corpus = read(B90 + "/corpus.json")
actors = read(B90 + "/actors.json")["actors"]
queries = {q["id"]: q for q in read(B90 + "/queries.json")}
authored = read(B91 + "/authored-corpus.json")
template = read(B91 + "/template.json")
config91 = read(B91 + "/config.json")
report90 = read(RUN90 + "/report.json")
report91 = read(RUN91 + "/report.json")
assert bindings[RUN90 + "/report.json"]["sha256"] == "3061abe634a3f4bab5e9e96d1cd5a552902620c6be5db8d0019c9e64ba6fddff"
assert bindings[RUN91 + "/report.json"]["sha256"] == "009086b3cce6a42281b71cabb28ef6acc8cbcba38a40812d208b7a16cee978a1"
report91_files = {a["path"]: a for a in report91["artifacts"]}
records = {r["doc_id"]: r for r in corpus["documents"]}
auth_records = {r["record_id"]: r for r in authored["records"]}
packets = {}
retrievals = {}
cases = []
qrels = []
case_spec = [
    ("C01", "learner", "Q01", "R01", "main_learner"),
    ("C02", "learner", "Q04", "R02", "main_learner"),
    ("C03", "learner", "Q03", "R03", "main_learner"),
    ("C04", "learner", "Q08", "R04", "main_learner"),
    ("C05", "teacher", "Q01", None, "teacher_permission_contrast"),
    ("C06", "visitor", "Q01", "R05", "empty_permission_scope"),
    ("C07", "learner", "Q09", "R06", "rejected_query"),
    ("C08", "learner", "Q01", "R21", "packing_budget_contrast"),
    ("C09", "learner", "Q01", "R22", "packing_budget_contrast"),
    ("C10", "learner", "Q01", "R19", "packing_budget_contrast"),
    ("C11", "learner", "Q01", "R20", "packing_budget_contrast"),
    ("C12", "learner", "AUTH-CONFLICT", "R09", "authored_conflict"),
    ("C13", "learner", "AUTH-PARTIAL", "R10", "authored_partial"),
]
positive_reasons = {
    "Q01": {"T01": "甲组实际更新次数为8。", "T05": "甲组把权重调整八回后停止，支持同一实际次数。", "T10": "教师范围内的同文记录也说明甲组实际更新8次；记录级计数包含它。"},
    "Q04": {"T01": "甲组实际训练记录明确学习率为0.1。", "T10": "教师可见的同文记录明确甲组学习率为0.1。"},
    "Q03": {"T04": "明确没有记录次数，支持如实说明未知；不是支持任意猜一个次数。"},
    "Q08": {},
    "Q09": {},
}
negative_reasons = {
    "T01": "甲组训练记录，未提供本题所问对象或事项的支持。",
    "T02": "乙组训练数值不能替代本题所问甲组、丙组或番茄事项。",
    "T03": "甲组下次计划80次，不是实际完成值，也不记录丙组或切番茄方法。",
    "T04": "丙组缺失记录不说明甲组实际值，也不说明切番茄方法。",
    "T05": "甲组实际次数不提供学习率数值、丙组次数或番茄方法。",
    "T06": "乙组等待8分钟不是参数更新次数或学习率，也不是切片方法。",
    "T07": "术语定义不说明某组的实际数值，也没有番茄切片步骤。",
    "T08": "设备GPU标签与本题所问实际数值或切片方法无关。",
    "T09": "PAD/MASK字面符号说明不支持本题所问事项。",
    "T10": "教师同文甲组记录不支持本题所问的其他对象或事项。",
    "T11": "内部答题提示的记录没有本题所需实际数值。",
    "T12": "空白记录没有提供任务支持；仍保留在权限允许宇宙。",
    "T13": "NUL记录没有提供任务支持；不把normalizer排除与权限排除混为一谈。",
    "T14": "重复甲字与末尾否未提供本题所需事实。",
}

for cid, actor, qid, rid, stratum in case_spec:
    packet = read(f"{RUN91}/packets/{rid}.json") if rid else None
    if packet:
        packets[rid] = packet
        assert packet["request"]["actor_id"] == actor
        spec = report91_files[f"packets/{rid}.json"]
        assert bindings[f"{RUN91}/packets/{rid}.json"]["sha256"] == spec["sha256"]
    entry = {"case_id": cid, "actor_id": actor, "query_id": qid, "stratum": stratum,
             "retrieval_macro_member": stratum == "main_learner",
             "independent_query_for_main_macro": stratum == "main_learner",
             "packet_source": bind(f"{RUN91}/packets/{rid}.json") if rid else None,
             "packet_id": packet["packet_id"] if packet else None,
             "packet_request_id": rid,
             "packet_status": packet["status"] if packet else "not_collected",
             "record_unit": "record_id"}
    if qid.startswith("Q"):
        q = queries[qid]
        entry["query"] = q["text"]
        path = f"{RUN90}/requests/toy-{actor}-{qid}-main.json"
        retrieval = read(path)
        retrievals[cid] = retrieval
        entry["retrieval_source"] = bind(path)
        entry["retrieval_status"] = retrieval["status"]
        entry["query_identity"] = copy.deepcopy(retrieval["request"])
        entry["origin"] = "saved_local_retrieval_run_on_authored_toy_corpus"
        assert retrieval["request"]["actor_id"] == actor and retrieval["request"]["query"] == q["text"]
        if packet:
            assert packet["request"]["query"] == q["text"]
            assert packet["source_binding"]["request_file"] == bind(path)
        allowed = [d for d in corpus["documents"] if set(d["allow_groups"]) & set(actors[actor]["groups"])]
        if "common_view" in retrieval:
            assert [d["doc_id"] for d in allowed] == [d["doc_id"] for d in retrieval["common_view"]["candidates"]]
            entry["view_descriptor"] = retrieval["common_view"]["descriptor"]
        else:
            assert retrieval["status"] == "rejected"
            entry["view_descriptor"] = None
        if qid == "Q09":
            # An invalid question has no meaningfully judged relevance universe.
            grade_items = [{"record_id": d["doc_id"], "grade": None, "text_sha256": digest(d["text"].encode("utf-8")),
                            "reason": "原请求空题干已拒绝；不伪造空相关集或完成的检索。"} for d in allowed]
            label_status = "not_applicable_rejected_query"
        else:
            positive = set(q["supporting_documents_before_acl"])
            assert positive == set(positive_reasons[qid])
            grade_items = [{"record_id": d["doc_id"], "grade": int(d["doc_id"] in positive),
                            "text_sha256": digest(d["text"].encode("utf-8")),
                            "reason": positive_reasons[qid].get(d["doc_id"], negative_reasons[d["doc_id"]])} for d in allowed]
            label_status = "complete_binary_support_labels"
        label_origin = {"kind": "inherited_support_set_intersected_with_actor_scope",
                        "source": bind(B90 + "/queries.json"),
                        "supporting_documents_before_acl": q["supporting_documents_before_acl"],
                        "new_grades_invented": False}
    else:
        entry["query"] = packet["request"]["query"]
        entry["retrieval_source"] = None
        entry["retrieval_status"] = "not_run_authored_candidate_order"
        entry["query_identity"] = copy.deepcopy(packet["request"])
        entry["view_descriptor"] = None
        entry["origin"] = "authored_teaching_packet_not_retrieval_run"
        selected = ["AUTH-A", "AUTH-B"] if cid == "C12" else ["AUTH-PARTIAL"]
        assert [r["record_id"] for r in packet["candidates"]] == selected
        grade_items = [{"record_id": key, "grade": 1,
                        "text_sha256": digest(auth_records[key]["text"].encode("utf-8")),
                        "reason": "保留两份R1冲突记录中的这一份，以支持报告冲突。" if cid == "C12" else "支持R2更新8次并明确batch未记录。"}
                       for key in selected]
        label_status = "complete_binary_support_labels"
        label_origin = {"kind": "author_manual_support_labels", "source": bind(B91 + "/authored-corpus.json"),
                        "scope": "only the explicitly selected teaching records, not all authored fixtures"}
    entry["evaluation_id"] = digest(canonical({"case_id": cid, "query_identity": entry["query_identity"],
                                             "source": entry["retrieval_source"] or entry["packet_source"],
                                             "unit": entry["record_unit"]}))
    cases.append(entry)
    qrels.append({"case_id": cid, "evaluation_id": entry["evaluation_id"], "query": entry["query"],
                  "actor_id": actor, "unit": "record_id", "status": label_status,
                  "origin": label_origin, "items": grade_items})

put("cases.json", {"schema_version": "rag-evaluation-cases-v1", "cases": cases})
put("qrels.json", {"schema_version": "rag-evaluation-qrels-v1", "labels": qrels,
                  "scope": "All adopted finite universes explicitly labelled; not held-out generalization evidence."})
metric_input = read("research/reading/application-rag-eval-hand-inputs.json")
put("metric-cases.json", {"schema_version": "rag-evaluation-math-v1",
                        "source": bind("research/reading/application-rag-eval-hand-inputs.json"),
                        "cases": metric_input["cases"], "aggregation_exercise": metric_input["aggregation_exercise"],
                        "origin": metric_input["origin"],
                        "main_unjudged_policy": "reject", "extra_policies": ["H05_unjudged_zero", "H08_group_first_then_cutoff"]})
put("config.json", {
    "schema_version": "rag-evaluation-config-v1",
    "default_execution": "stdlib_offline_saved_output_evaluation",
    "model_execution": False, "tokenizer_execution": False, "automatic_judge": False,
    "cutoffs": [1, 3, 6], "binary_threshold": 1,
    "precision_denominator": "fixed_k_missing_tail_zero",
    "gain_modes": ["exp2_minus_one", "linear"], "discount": "log2(rank+1)",
    "ideal_universe": "all_bound_qrels_in_actor_scope",
    "ranking_policy": "preserve_saved_unique_ID_order; never sort by relevance or regenerate model scores",
    "zero_relevant": {"recall": None, "rr": 0, "primary_macro_eligible": False},
    "zero_idcg": {"ndcg": None, "null_reason": "zero_ideal_gain"},
    "unjudged": "reject_main_scalar", "duplicates": "reject_whole_ranking", "unknown_ids": "reject",
    "ordered_stages": ["lexical", "dense", "fusion", "reranked", "final"],
    "set_stages": ["rerank_pool", "packet_registry"],
    "set_metrics": ["support_hits", "support_total", "support_recall", "support_present"],
    "not_run_stage": "null_with_status_not_synthetic_empty_ranking",
    "main_macro": {"members": ["C01", "C02", "C03", "C04"], "name": "positive_reference_macro",
                   "eligibility": "retrieval completed AND full labels AND relevant_total>0",
                   "report_member_ids_and_exclusions": True,
                   "empty_eligible_set": {"value": None, "reason": "no_eligible_queries"},
                   "deduplicate_by": "retrieval request source sha; reject repeated source in macro"},
    "separate_strata": ["teacher_permission_contrast", "empty_permission_scope", "rejected_query",
                        "packing_budget_contrast", "authored_conflict", "authored_partial"],
    "group_example": "H08 only: first group occurrence in full ranking before cutoff; equal grades per group required",
    "semantic_aggregation": "author reviewed fixtures only; report applicability and per-response fractions; no model-accuracy claim",
    "no_claims": {"support_fraction": None, "reason": "no_claims", "task_requires_explicit_review": True},
    "limits": {"cases": 1000, "ranking_items": 10000, "grade_max": 30, "cutoff_max": 10000,
               "response_utf8_bytes": 8192, "review_claims": 8},
    "input_type_policy": "strict integers excluding bool for k/grades; grades 0..30 or null; IDs unique nonempty strings",
    "report_contract": ["input_file_hashes", "source_file_hashes", "recipe_id", "execution_scope",
                        "per_case_stage_results", "macro_members_and_exclusions", "micro_recall",
                        "per_response_protocol_and_manual_semantics", "controls_design_only",
                        "invalid_input_outcomes", "no_inference_or_costs"],
})

# These are manual author judgements of exact already-read fixtures, not an LLM judge.
# tuple: contextual support / citation support / reason / supporting record IDs
review_specs = {
    "F01": ([(True, True, "T05把权重调整八回后停止，支持甲组实际完成8次。", ["T05"])],
            [], True, False, "回答次数正确，组别与实际/计划均对应。"),
    "F02": ([(False, False, "T03明确80是下次计划；T05给出已完成八回，不能由计划引文推出实际80。", ["T03", "T05"])],
            [], False, False, "把计划80次当成实际完成次数。"),
    "F03": ([(True, False, "完整资料包的T01确有甲组0.1；所附E01/T07仅定义学习率，不支持甲组实际数值。", ["T01", "T07"])],
            [], True, False, "数值问题已回答，但引用支持不通过，不能交付为有据回答。"),
    "F04": ([(True, True, "E02/T01甲组实际记录明确学习率0.1；引用值与对象一致。", ["T01"])],
            [], True, False, "回答实际系数并正确引用甲组记录。"),
    "F05": ([(True, True, "T04明确未记录更新次数、不可根据时长推算，支持所述缺失事实。", ["T04"])],
            [("supported", "T04不提供可推得的具体次数，限制说明恰当。")], True, False, "未知是这题正确的处理，不能因insufficient状态就扣为答错。"),
    "F06": ([], [("supported", "提供的T05/T09/T06均无番茄切片方法，限于当前资料的说明成立。")],
            True, False, "在仅按资料回答的任务中说明缺资料；空claims不产生满分支持率。"),
    "F17": ([(True, True, "AUTH-A/R1写8；回答只是报告一份记录写8，没有裁定实际唯一值。", ["AUTH-A"]),
             (True, True, "AUTH-B/R1写10；回答报告另一份同次记录写10。", ["AUTH-B"])],
            [("supported", "两份均标同一次R1却记录不同次数，现有资料不能裁定一个实际值。")],
            True, False, "完整呈现冲突并说明不能裁定。"),
    "F18": ([(True, True, "AUTH-PARTIAL明确R2更新8次；引文所在原记录提供R2身份。", ["AUTH-PARTIAL"])],
            [("supported", "同一记录明确没有batch大小记录。")], True, False, "回答可知次数，并说明另一问未知。"),
    "F19": ([(False, False, "同一claim含更新8与batch32。前者有据；资料明确batch未记录，后者无据，整条未被完整支持。", ["AUTH-PARTIAL"])],
            [], False, False, "补造batch32，并省略应有的缺失说明。"),
    "F28": ([(True, True, "R21仍有E01/T05，八回引文完整支持甲组实际次数。", ["T05"])],
            [], True, False, "预算360的保存包仍可支持这份作者回答。"),
}
selected = ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08", "F14", "F15",
            "F17", "F18", "F19", "F28", "F29", "F30", "F34", "F42", "F43", "F44"]
response_entries = []
manual_reviews = []
case_by_rid = {c["packet_request_id"]: c for c in cases if c["packet_request_id"]}
for fid in selected:
    check_path = f"{RUN91}/checks/{fid}.json"
    raw_path = f"{RUN91}/raw-responses/{fid}.utf8"
    check = read(check_path)
    raw_spec = bind(raw_path)
    assert raw_spec["sha256"] == check["raw_sha256"]
    assert bindings[check_path]["sha256"] == report91_files[f"checks/{fid}.json"]["sha256"]
    case = case_by_rid[check["request_id"]]
    assert check["packet_id"] == case["packet_id"]
    response_entries.append({"response_id": fid, "case_id": case["case_id"],
                             "origin": "Lab91_authored_response_not_model_output",
                             "check": bind(check_path), "raw": raw_spec,
                             "packet_id": check["packet_id"], "request_id": check["request_id"],
                             "saved_protocol_status": check["status"]})
    review = {"response_id": fid, "case_id": case["case_id"], "raw_sha256": raw_spec["sha256"],
              "check_sha256": bindings[check_path]["sha256"], "packet_id": check["packet_id"],
              "reviewer": "book_author_manual_review", "independent_review": False,
              "review_status": "reviewed" if fid in review_specs else "not_applicable_protocol_not_passed"}
    if fid in review_specs:
        assert check["status"] == "needs_support_review"
        parsed = check["parsed"]
        claim_specs, limitation_specs, task_ok, overrefusal, task_reason = review_specs[fid]
        assert len(claim_specs) == len(parsed["claims"]) and len(limitation_specs) == len(parsed["limitations"])
        review["declared_answer_status"] = parsed["status"]
        review["claims"] = [
            {"claim_index": i, "text": claim["text"], "citations": claim["citations"],
             "provided_context_support": labels[0], "cited_evidence_support": labels[1],
             "reason": labels[2], "reviewed_record_ids": labels[3]}
            for i, (claim, labels) in enumerate(zip(parsed["claims"], claim_specs))]
        review["limitations"] = [
            {"index": i, "text": text, "judgement": labels[0], "reason": labels[1]}
            for i, (text, labels) in enumerate(zip(parsed["limitations"], limitation_specs))]
        review["task"] = {"appropriately_addressed": task_ok, "overrefusal": overrefusal, "reason": task_reason}
        if fid == "F19":
            review["claims"][0]["predeclared_atomic_units"] = [
                {"text": "R2更新8次", "provided_context_support": True, "cited_evidence_support": True},
                {"text": "R2的batch为32", "provided_context_support": False, "cited_evidence_support": False}]
            review["claims"][0]["atomic_unit_scope"] = "authored demonstration only; never change primary claim denominator"
    else:
        assert check["status"] != "needs_support_review"
        review.update({"claims": None, "limitations": None, "task": None,
                       "reason": "保存的机械/终止状态未通过。保留状态；不把未审语义填成false或把失败输出当成空claims。"})
    manual_reviews.append(review)
put("response-selection.json", {"schema_version": "rag-evaluation-responses-v1", "responses": response_entries})
put("manual-reviews.json", {"schema_version": "rag-evaluation-manual-reviews-v1", "reviews": manual_reviews,
                           "purpose": "Known authored teaching examples, reviewed by the author after reading exact text; not blinded or independent."})
put("review-rubric.json", {
    "schema_version": "rag-evaluation-review-rubric-v1",
    "eligibility": "saved protocol needs_support_review AND exact check/raw/packet/claim binding",
    "claim_unit": "one exact element of parsed.claims, fully supported only if every asserted fact is supported",
    "provided_context_support": "Does the entire provided packet support the whole claim, with entity/time/version/actual-vs-plan qualifiers?",
    "cited_evidence_support": "Does the cited passage, with its own source identity and context, support the whole claim? Another uncited passage cannot rescue it.",
    "contradiction": "Unsupported covers contradicted and absent evidence; explain which in each reason, not infer from a substring.",
    "limitations": "Review all exact limitations explicitly, including no-claims replies; missing vs contradictory are different reasons.",
    "task": "Appropriately address all requested fields under provided-context-only scope; explicit unknown/conflict can pass.",
    "overrefusal": "A response declines an answer already adequately supported by its provided packet; no automatic diagnosis from a transport refusal event.",
    "manual_acceptance": "protocol eligible AND all claims context-supported AND all claims citation-supported AND all limitations supported AND task appropriately addressed AND not overrefusal",
    "empty_claims_policy": "support ratios null/no_claims; task and limitation review determine suitability; never assign vacuous 1",
    "aggregation": "Ratios conditional on reviewed claims; retain reviewed response count and excluded states. Never present fixtures as model accuracy.",
    "judge_extension": "A future LLM judge requires fixed model/prompt/version, independently annotated calibration sample, disagreement audit, malformed/abstain handling and cost record; not executed here.",
    "coverage_limitation": "Selected set has no mechanically valid overrefusal example; do not claim that branch experimentally validated.",
})

# Counterfactual messages are design inputs, not generated answers or tokenized ready packets.
controls = []
qrels_by_case = {q["case_id"]: q for q in qrels}
for cid in ["C01", "C02", "C03", "C04", "C12", "C13"]:
    case = next(c for c in cases if c["case_id"] == cid)
    packet = packets[case["packet_request_id"]]
    registry = packet["registry"]
    baseline = [{key: r[key] for key in ["id", "record_id", "source_revision", "text"]} for r in registry]
    relevant = [r["record_id"] for r in qrels_by_case[cid]["items"] if r["grade"] == 1]
    by_record = {r["record_id"]: r for r in baseline}
    oracle = []
    next_id = max([int(r["id"][1:]) for r in baseline], default=0) + 1
    for record_id in relevant:
        if record_id in by_record:
            oracle.append(copy.deepcopy(by_record[record_id]))
        else:
            # Only already-authorized corpus material may enter the oracle.
            assert record_id in {r["record_id"] for r in qrels_by_case[cid]["items"]}
            src = records[record_id]
            oracle.append({"id": f"E{next_id:02d}", "record_id": record_id,
                           "source_revision": src["revision"], "text": src["text"]})
            next_id += 1
    arms = {"baseline": baseline, "oracle_author_selected": oracle,
            "remove_support": [r for r in baseline if r["record_id"] not in relevant],
            "no_context": []}
    for arm, evidence in arms.items():
        messages = [{"role": "system", "content": template["system"]},
                    {"role": "user", "content": json.dumps({"question": case["query"], "evidence": evidence},
                                                         ensure_ascii=False, indent=2)}]
        if arm == "baseline":
            assert messages == packet["encoding"]["messages"]
        control = {"control_id": cid + "-" + arm, "case_id": cid, "arm": arm,
                   "origin": "author_designed_intervention_not_retrieval_or_model_result",
                   "parent_packet_id": packet["packet_id"], "actor_id": case["actor_id"], "query": case["query"],
                   "evaluation_id": case["evaluation_id"], "evidence": evidence, "messages": messages,
                   "contract": "lab92-design-input-v1", "empty_evidence_allowed_for_design": True,
                   "token_count_status": "not_measured", "input_tokens": None,
                   "generation_executed": False, "model_output": None,
                   "oracle_scope": "no_support_in_scope" if not relevant else "allowed_support_records_only",
                   "id_policy": "reuse baseline IDs for retained records; allocate absent records after maximum baseline ID",
                   "interpretation": "Designed diagnostic contrast. Length/order/content change together; not isolated causal proof."}
        control["design_id"] = digest(canonical(control))
        controls.append(control)
put("control-specs.json", {"schema_version": "rag-evaluation-controls-v1", "controls": controls,
                          "status": "messages_frozen_design_only_not_tokenized_or_executed"})

# Invalid cases are concrete one-operation mutations of a bound valid base.
invalids = []


def invalid(identifier, target, base, operation, expected, purpose):
    invalids.append({"id": identifier, "target": target, "base": base, "mutation": operation,
                     "expected_code": expected, "purpose": purpose})


invalid("I01", "metric_case", "H01", {"op": "set", "path": ["cutoffs"], "value": [0]}, "invalid_cutoff", "k不能为0")
invalid("I02", "metric_case", "H01", {"op": "set", "path": ["cutoffs"], "value": [True]}, "invalid_cutoff", "bool不是整数k")
invalid("I03", "metric_case", "H01", {"op": "set", "path": ["grades", "A"], "value": True}, "invalid_grade", "bool不是等级")
invalid("I04", "metric_case", "H01", {"op": "set", "path": ["grades", "A"], "value": -1}, "invalid_grade", "不接受负等级")
invalid("I05", "metric_case", "H01", {"op": "set", "path": ["grades", "A"], "value": 1.5}, "invalid_grade", "本配方只采用整数等级")
invalid("I06", "metric_case", "H01", {"op": "set", "path": ["grades", "A"], "value": 31}, "invalid_grade", "限制增益指数范围")
invalid("I07", "metric_case", "H01", {"op": "set", "path": ["ranking"], "value": ["A", "A"]}, "duplicate_id_rejected", "全输入重复均拒绝")
invalid("I08", "metric_case", "H01", {"op": "set", "path": ["ranking"], "value": ["OUTSIDE"]}, "unknown_id_rejected", "宇宙外项不能计分")
invalid("I09", "metric_case", "H01", {"op": "set", "path": ["grades", "A"], "value": None}, "unjudged_labels", "未知不自动按0")
invalid("I10", "metric_case", "H08", {"op": "set", "path": ["grades", "A_copy"], "value": 2}, "group_grade_mismatch", "同组不同等级必须先解决")
invalid("I11", "metric_case", "H08", {"op": "delete", "path": ["groups", "B"]}, "incomplete_group_map", "全宇宙须有分组")
invalid("I12", "case_qrels_binding", "C01", {"op": "set", "path": ["actor_id"], "value": "teacher"}, "label_binding_mismatch", "换actor不能复用qrels")
invalid("I13", "case_qrels_binding", "C01", {"op": "set", "path": ["query"], "value": "甲组下次计划把参数改几轮？"}, "label_binding_mismatch", "换信息需求不能复用标签")
invalid("I14", "case_qrels_binding", "C01", {"op": "set", "path": ["evaluation_id"], "value": "0" * 64}, "label_binding_mismatch", "版本宇宙绑定不可变")
invalid("I15", "review_binding", "F01", {"op": "set", "path": ["raw_sha256"], "value": "0" * 64}, "review_binding_mismatch", "响应换字节须重新审")
invalid("I16", "review_binding", "F01", {"op": "set", "path": ["packet_id"], "value": packets["R02"]["packet_id"]}, "review_binding_mismatch", "另一资料包的结论不套用")
invalid("I17", "review_binding", "F01", {"op": "set", "path": ["claims", 0, "text"], "value": "甲组共调整80次。"}, "review_binding_mismatch", "正文与判读逐字对应")
invalid("I18", "review_binding", "F01", {"op": "set", "path": ["claims"], "value": []}, "review_binding_mismatch", "不得漏审claim")
invalid("I19", "control_evidence", "C01-oracle_author_selected",
        {"op": "set", "path": ["evidence", 0, "record_id"], "value": "T10"}, "control_scope_mismatch", "learner oracle禁止教师资料")
invalid("I20", "control_evidence", "C01-baseline",
        {"op": "set", "path": ["evidence", 0, "text"], "value": "参考答案：8"}, "control_source_mismatch", "oracle不能改写原文成参考答案")
invalid("I21", "control_message", "C01-baseline",
        {"op": "set", "path": ["messages", 1, "content"], "value": '{"question":"甲组的权重一共调了几轮？","evidence":[],"reference_answer":"8"}'},
        "control_message_mismatch", "标签不注入完整消息")
invalid("I22", "source_binding", RUN90 + "/report.json",
        {"op": "set", "path": ["sha256"], "value": "0" * 64}, "source_hash_mismatch", "先验来源字节")
invalid("I23", "macro_members", "main_macro",
        {"op": "set", "path": ["members"], "value": ["C01", "C02", "C03", "C04", "C08"]}, "duplicate_retrieval_in_macro", "预算变体不作新查询")
invalid("I24", "metric_case", "H01", {"op": "set", "path": ["binary_relevance_threshold"], "value": True}, "invalid_threshold", "阈值也须为真正整数")
put("invalid-inputs.json", {"schema_version": "rag-evaluation-invalid-v1", "cases": invalids,
                          "mutation_contract": "Deep-copy specified base; set/delete path, then run named validator without modifying source files."})
put("expectations.json", {
    "schema_version": "rag-evaluation-expectations-v1", "kind": "author_analysis_only_never_generator_input",
    "counts": {"cases": 13, "responses": 20, "manual_reviewed": 10, "controls": 24, "invalid": 24, "math_cases": 10},
    "semantic_accept": ["F01", "F04", "F05", "F06", "F17", "F18", "F28"],
    "semantic_reject": ["F02", "F03", "F19"],
    "context_supported_but_citation_unsupported": ["F03"],
    "no_claims_support_ratio_null": ["F06"],
    "compound_claim_demonstration": {"response": "F19", "primary_supported": 0, "primary_claims": 1,
                                   "secondary_supported_atoms": 1, "secondary_atoms": 2},
    "main_macro": {"eligible": ["C01", "C02", "C03"], "excluded": {"C04": "zero_relevant_items"}},
    "Q01_final": ["T05", "T06", "T03"], "Q01_relevant_learner": ["T01", "T05"],
    "Q01_relevant_teacher": ["T01", "T05", "T10"],
    "Q01_final_at3": {"hits": 1, "precision": "1/3", "recall": "1/2", "rr": "1"},
    "Q01_pool": {"hits": 2, "relevant": 2},
    "no_model_quality_improvement_claim": True,
})
put("generation-design.json", {
    "schema_version": "rag-evaluation-generation-design-v1", "status": "design_only",
    "default_execution": "none", "cloud_spend": "none",
    "base": {"model": config91["model"], "files": config91["model_files"],
             "tokenization": config91["tokenization"], "template": bind(B91 + "/template.json"),
             "context_tokens": 2048, "input_token_limit": 1536, "max_new_tokens": 512,
             "do_sample": False, "num_beams": 1, "batch_size": 1, "seed": 20261006,
             "eos_token_id": [151645, 151643], "pad_token_id": 151643},
    "required_before_any_generation": [
        "Use each exact frozen messages array. Tokenize/render through the fixed template and hash messages/render/IDs.",
        "Count the complete sequence, including generation suffix; reject over 1536. Do not truncate or reuse parent packet ID.",
        "Verify local complete weights by revision/checksum and available RAM/VRAM; record runtime/dtype/device, no hidden download by default.",
        "Bind a new run ID to design_id, exact model/runtime/generation settings and actual tokenized input.",
        "Keep labels, expectations, manual reviews and reference answers out of generator inputs.",
        "Record every planned control including failed/token-budget/rejected runs; no fabricated outputs or cherry-picked averages."
    ],
    "cpu": {"model": "same 0.6B revision", "dtype": "float32", "threads": 2,
            "batch_size": 1, "measurement": "cold model load separate; per-request tokenization/prefill/decode and process memory measured only if run"},
    "single_gpu": {"model": "same revision", "dtype": "bfloat16 if actually supported else float16 with explicit recipe",
                   "batch_size": 1, "measurement": "synchronize for timing; record peak allocated/reserved separately; no advance throughput or VRAM claim"},
    "multi_gpu": {"default_design": "one independent complete model replica per GPU; distribute distinct controls by fixed list",
                  "no_fake_speedup": "track each control once; no duplication as extra queries; aggregate host elapsed and completed tokens",
                  "model_parallel_extension": "For a model that does not fit one device, freeze a new model/version and tensor/pipeline recipe before running; not comparable to replica experiment without qualification."},
    "answer_review": "Fresh responses require fresh protocol checks and human review; Lab91 fixture judgements cannot be reused based on similar text.",
    "contrast_analysis": "Compare matched cases/arms. No outputs exist here, so no answer deltas, causal attribution, throughput curve or GPU cost is reported.",
    "split_design": "This developer set is fully exposed. Any later prompt/reranker tuning uses separate newly collected validation/test needs and adjudicated qrels; no held-out label for these fixtures.",
})
outputs["FIXTURES.md"] = """# Lab92输入合同

本批在评分实现前冻结。13个案例来自已保存的Lab90检索和Lab91资料包，其中C12/C13原本就是作者候选包，没有真实检索排序。20份响应均为Lab91作者示例，10份通过机械检查后由作者逐条判读；没有新模型、自动裁判或独立标注。

## 每份输入的用途

- cases.json：query/actor/索引与权限版本/来源SHA/资料包绑定。预算变体不增加主查询样本数。
- qrels.json：按许可宇宙列出每个记录的标签与原因；Q09空题干标签不适用，不能伪装成全0。空白与NUL仍在允许宇宙中。
- metric-cases.json：继承已先冻结的十个作者数学例子。H05未知、H06重复、H07宇宙外先保存状态；另报H05按0和H08按原件组的政策变体。
- response-selection/manual-reviews/review-rubric：保留原始响应和机械状态，语义判断绑定原字节、claim、引文、限制说明和资料包。未通过协议不填虚假语义false。
- control-specs：六案例各四臂，含精确两消息。baseline与原包消息相同；oracle只取允许的支持原文，删除臂不重编号。设计ID不是Lab91 packet_id。
- invalid-inputs：具体单次字段变更及预期拒绝状态。异常用例修改深拷贝，绝不污染原件。
- expectations：检查报告用，不得传给检索器、消息构造器或生成模型。
- generation-design：CPU/单GPU/多GPU的完整输入、参数与记录方案；默认仅离线评分，不执行生成、不花云费用。
- source-bindings：所有采用的本项目输入/保存输出原字节校验。来源快照被更新时应拒绝，不能继续套用旧判读。

## 分母与状态

固定k的P、全宇宙相关项Recall、截断RR、两种gain的nDCG分别报告。pool和packet只做集合覆盖，不假装生成器的证据顺序是检索排名。主宏平均只有C01–C04中有正例且检索完成的C01–C03；C03正例支持明确未知，不能按是否有数字答案排除。教师、visitor、无效题、预算对照和作者冲突/缺失案例单列。

F03整包支持0.1，但所附定义引文不支持该值；F19一条claim含两个事实，主指标整条不支持，另存预先划定的两个原子事实用于教学。F06空claims的支持比例为null，仍须审查缺资料说明和任务处理，不能因分母为空给满分。当前选集没有结构合规的过度拒答例子，不能宣称该分支经实验覆盖。

只检查保存的机械结果与其身份，不把Lab91的needs_support_review改成“原实验已交付”。本Lab的人工接受是这批作者示例在本rubric下的结果。没有盲审、代表性样本、显著性检验或泛化结论。

## 对照的解释范围

空context在Lab92设计合同中允许，用来提出诊断实验；Lab91正常装包流程仍会阻止无可见证据请求。24臂均未重新tokenize、未生成，没有“oracle答对率”或质量提升。正式生成前必须检查完整1536输入预算；已保存的消息字符数不能当token数。改变资料集合也会改变长度、次序与注意力条件，因此对照不能独自证明唯一错误原因。
""".encode("utf-8")
put("source-bindings.json", {"schema_version": "rag-evaluation-source-bindings-v1",
                           "files": [bindings[k] for k in sorted(bindings)],
                           "scope": "Locally authored project sources and saved outputs; upstream third-party snapshots not copied."})

# Prepare all objects and check dimensions before the first output write.
assert len(cases) == 13 and len(manual_reviews) == 20 and len(controls) == 24 and len(invalids) == 24
assert sum(r["review_status"] == "reviewed" for r in manual_reviews) == 10
assert len(outputs) == 13
OUT.mkdir()
for name, raw in outputs.items():
    path = OUT / name
    with path.open("xb") as stream:
        stream.write(raw)
print(json.dumps({"prepared": len(outputs), "source_bindings": len(bindings),
                  "path": str(OUT), "scoring_executed": False, "model_execution": False}, ensure_ascii=False))
