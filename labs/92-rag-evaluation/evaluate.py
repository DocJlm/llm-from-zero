"""Evaluate fixed saved retrievals and author-reviewed examples with stdlib only."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import platform
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
FREEZE = ROOT / "research/application-rag-eval-lab-freeze.json"


class EvaluationError(ValueError):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(detail)


def require(condition, code, detail):
    if not condition:
        raise EvaluationError(code, detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate_json_key", str(key))
        out[key] = value
    return out


def reject_constant(value):
    raise EvaluationError("nonfinite_json_number", value)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)


def file_spec(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def verify_file(spec):
    path = (ROOT / spec["path"]).resolve()
    require(path.is_relative_to(ROOT), "source_path_outside_root", spec["path"])
    require(path.is_file(), "source_missing", spec["path"])
    raw = path.read_bytes()
    require(len(raw) == spec["bytes"] and sha(raw) == spec["sha256"], "source_hash_mismatch", spec["path"])
    return path


def ratio(numerator, denominator, reason=None):
    if denominator == 0:
        return {"numerator": numerator, "denominator": 0, "fraction": None, "float": None,
                "null_reason": reason or "zero_denominator"}
    f = Fraction(numerator, denominator)
    return {"numerator": numerator, "denominator": denominator, "fraction": str(f),
            "float": float(f), "null_reason": None}


def valid_ids(items):
    return isinstance(items, list) and all(type(s) is str and s.strip() for s in items)


def validate_math(case):
    grades, ranking, cutoffs = case["grades"], case["ranking"], case["cutoffs"]
    require(isinstance(grades, dict) and all(type(k) is str and k.strip() for k in grades),
            "invalid_grade_map", "Grades must be an ID mapping")
    require(all(v is None or type(v) is int and 0 <= v <= 30 for v in grades.values()),
            "invalid_grade", "Grade must be null or integer 0..30 excluding bool")
    require(isinstance(cutoffs, list) and cutoffs and len(set(map(str, cutoffs))) == len(cutoffs)
            and all(type(k) is int and 1 <= k <= 10000 for k in cutoffs),
            "invalid_cutoff", "Distinct integer cutoffs 1..10000 required")
    threshold = case.get("binary_relevance_threshold", 1)
    require(type(threshold) is int and 1 <= threshold <= 30, "invalid_threshold", "Integer threshold 1..30 required")
    require(valid_ids(ranking) and len(ranking) <= 10000, "invalid_ranking", "Bounded list of nonempty IDs required")
    require(len(set(ranking)) == len(ranking), "duplicate_id_rejected", "Duplicate in full ranking, including beyond k")
    require(set(ranking) <= grades.keys(), "unknown_id_rejected", "Ranking ID absent from qrels")
    require(all(g is not None for g in grades.values()), "unjudged_labels", "Complete qrels required for main scalar")
    if "groups" in case:
        groups = case["groups"]
        require(isinstance(groups, dict) and set(groups) == set(grades)
                and all(type(v) is str and v.strip() for v in groups.values()),
                "incomplete_group_map", "Map every universe item to a group")
        seen = {}
        for key, group in groups.items():
            require(group not in seen or seen[group] == grades[key],
                    "group_grade_mismatch", "Conflicting grades within original group")
            seen[group] = grades[key]


def score_ranking(grades, ranking, k, threshold=1):
    """Full-judgement, unique-record metrics. Callers must validate the input."""
    positive = {key for key, grade in grades.items() if grade >= threshold}
    prefix = ranking[:k]
    hits = sum(key in positive for key in prefix)
    first = next((i for i, key in enumerate(prefix, 1) if key in positive), None)
    result = {"k": k, "ranking_prefix": prefix, "returned": len(prefix), "missing_tail": max(0, k-len(prefix)),
              "relevant_ids": sorted(positive), "relevant_total": len(positive), "hits": hits,
              "precision": ratio(hits, k), "recall": ratio(hits, len(positive), "zero_relevant_items"),
              "rr": ratio(1, first) if first else ratio(0, 1),
              "positive_reference_macro_eligible": bool(positive), "gain_results": {}}
    ideal = sorted(grades, key=lambda key: (-grades[key], key))[:k]
    for mode in ["exp2_minus_one", "linear"]:
        def terms(order):
            rows = []
            for i, key in enumerate(order, 1):
                grade = grades[key]
                gain = 2**grade - 1 if mode == "exp2_minus_one" else grade
                discount = math.log2(i + 1)
                rows.append({"rank": i, "id": key, "grade": grade, "gain": gain,
                             "discount_denominator": discount, "contribution": gain / discount})
            return rows
        actual_terms, ideal_terms = terms(prefix), terms(ideal)
        dcg = math.fsum(t["contribution"] for t in actual_terms)
        idcg = math.fsum(t["contribution"] for t in ideal_terms)
        ndcg = dcg / idcg if idcg else None
        require(ndcg is None or -1e-12 <= ndcg <= 1+1e-12, "invalid_ndcg_bound", "Check universe/order consistency")
        result["gain_results"][mode] = {"dcg": dcg, "idcg": idcg, "ndcg": ndcg,
                                       "null_reason": None if idcg else "zero_ideal_gain",
                                       "terms": actual_terms, "ideal_terms": ideal_terms}
    return result


def score_math_case(case):
    try:
        validate_math(case)
    except EvaluationError as exc:
        return {"case_id": case["case_id"], "status": exc.code, "detail": str(exc), "results": None}
    return {"case_id": case["case_id"], "status": "scored",
            "results": [score_ranking(case["grades"], case["ranking"], k,
                                      case.get("binary_relevance_threshold", 1)) for k in case["cutoffs"]]}


def score_set(grades, ids):
    require(valid_ids(ids) and len(set(ids)) == len(ids), "duplicate_id_rejected", "Set-stage IDs must be unique")
    require(set(ids) <= grades.keys(), "unknown_id_rejected", "Set item not in universe")
    positive = {key for key, grade in grades.items() if grade >= 1}
    hits = set(ids) & positive
    return {"ids": ids, "hits": len(hits), "support_ids": sorted(hits), "relevant_total": len(positive),
            "support_recall": ratio(len(hits), len(positive), "zero_relevant_items"),
            "support_present": bool(hits), "ranking_metrics": None}


class Evaluation:
    def __init__(self):
        freeze = read(FREEZE)
        for spec in freeze["files"]:
            verify_file(spec)
        self.input_specs = freeze["files"]
        self.config = read(LAB / "config.json")
        self.sources = read(LAB / "source-bindings.json")["files"]
        for spec in self.sources:
            verify_file(spec)
        self.source_by_path = {s["path"]: s for s in self.sources}
        self.cases = {c["case_id"]: c for c in read(LAB / "cases.json")["cases"]}
        self.labels = {q["case_id"]: q for q in read(LAB / "qrels.json")["labels"]}
        self.responses = {r["response_id"]: r for r in read(LAB / "response-selection.json")["responses"]}
        self.reviews = {r["response_id"]: r for r in read(LAB / "manual-reviews.json")["reviews"]}
        self.math_input = read(LAB / "metric-cases.json")
        self.math_cases = {c["case_id"]: c for c in self.math_input["cases"]}
        self.controls = {c["control_id"]: c for c in read(LAB / "control-specs.json")["controls"]}
        self.template = read(ROOT / "labs/91-grounded-answers/template.json")
        records = read(ROOT / "labs/90-fusion-reranking/corpus.json")["documents"]
        authored = read(ROOT / "labs/91-grounded-answers/authored-corpus.json")["records"]
        self.records = {r["doc_id"]: r for r in records}
        self.records.update({r["record_id"]: r for r in authored})
        self.rubric = read(LAB / "review-rubric.json")
        self.recipe_id = sha(canonical({"config": self.config, "rubric": self.rubric,
                                        "implementation_sha256": sha(Path(__file__).read_bytes())}))

    def bound_read(self, spec):
        require(self.source_by_path.get(spec["path"]) == spec, "source_binding_mismatch", spec["path"])
        return read(verify_file(spec))

    def validate_labels(self, case, label):
        require(all(label[key] == case[key] for key in ["case_id", "actor_id", "query", "evaluation_id"])
                and label["unit"] == case["record_unit"], "label_binding_mismatch", case["case_id"])
        expected_id = sha(canonical({"case_id": case["case_id"], "query_identity": case["query_identity"],
                                     "source": case["retrieval_source"] or case["packet_source"],
                                     "unit": case["record_unit"]}))
        require(expected_id == case["evaluation_id"], "case_identity_mismatch", case["case_id"])
        ids = [r["record_id"] for r in label["items"]]
        require(valid_ids(ids) and len(set(ids)) == len(ids), "invalid_label_universe", case["case_id"])
        if case["view_descriptor"] is not None:
            require(ids == [r["doc_id"] for r in case["view_descriptor"]["candidates"]],
                    "label_universe_mismatch", case["case_id"])
        for r in label["items"]:
            require(r["record_id"] in self.records and
                    r["text_sha256"] == sha(self.records[r["record_id"]]["text"].encode("utf-8")),
                    "label_source_mismatch", r["record_id"])
        if label["status"] != "not_applicable_rejected_query":
            validate_math({"grades": {r["record_id"]: r["grade"] for r in label["items"]},
                           "ranking": [], "cutoffs": self.config["cutoffs"]})

    def evaluate_case(self, case):
        label = self.labels[case["case_id"]]
        self.validate_labels(case, label)
        grades = {r["record_id"]: r["grade"] for r in label["items"]}
        out = {"case_id": case["case_id"], "origin": case["origin"], "stratum": case["stratum"],
               "evaluation_id": case["evaluation_id"], "retrieval_status": case["retrieval_status"],
               "packet_status": case["packet_status"], "ordered_stages": None, "set_stages": {},
               "positive_reference_macro_eligible": False, "stage_exclusions": {}}
        if case["retrieval_source"]:
            saved = self.bound_read(case["retrieval_source"])
            require(saved["request"] == case["query_identity"] and saved["status"] == case["retrieval_status"],
                    "retrieval_binding_mismatch", case["case_id"])
            if saved["status"] == "rejected":
                out["stage_exclusions"]["retrieval"] = "request_rejected_not_empty_completed_ranking"
            else:
                require(saved["status"] in ["ok", "no_candidates"], "unknown_retrieval_status", saved["status"])
                stages = {"lexical": saved["routes"]["lexical"], "dense": saved["routes"]["dense"]}
                for name in ["fusion", "reranked", "final"]:
                    stages[name] = [r["doc_id"] for r in saved[name]]
                pool = [r["doc_id"] for r in saved["rerank_pool"]]
                require(set(pool) <= set(stages["fusion"]) and set(stages["reranked"]) == set(pool)
                        and stages["final"] == stages["reranked"][:saved["request"]["return_k"]],
                        "stage_binding_mismatch", case["case_id"])
                out["ordered_stages"] = {}
                for name, ranking in stages.items():
                    validate_math({"grades": grades, "ranking": ranking, "cutoffs": self.config["cutoffs"]})
                    out["ordered_stages"][name] = [score_ranking(grades, ranking, k) for k in self.config["cutoffs"]]
                out["set_stages"]["rerank_pool"] = score_set(grades, pool)
                out["positive_reference_macro_eligible"] = any(g >= 1 for g in grades.values())
        else:
            out["stage_exclusions"]["retrieval"] = "authored_candidates_no_retrieval_run"
        if case["packet_source"]:
            packet = self.bound_read(case["packet_source"])
            require(packet["packet_id"] == case["packet_id"] and packet["request"]["query"] == case["query"]
                    and packet["request"]["actor_id"] == case["actor_id"], "packet_binding_mismatch", case["case_id"])
            if packet["status"] == "ready":
                out["set_stages"]["packet_registry"] = score_set(grades, [r["record_id"] for r in packet["registry"]])
                if not case["retrieval_source"]:
                    out["set_stages"]["authored_candidates"] = score_set(grades, [r["record_id"] for r in packet["candidates"]])
            else:
                out["set_stages"]["packet_registry"] = None
                out["stage_exclusions"]["packet_registry"] = packet["status"]
        else:
            out["set_stages"]["packet_registry"] = None
            out["stage_exclusions"]["packet_registry"] = "not_collected"
        return out

    def validate_review(self, resp, review):
        check = self.bound_read(resp["check"])
        raw = verify_file(resp["raw"]).read_bytes()
        require(review["response_id"] == resp["response_id"] and review["case_id"] == resp["case_id"]
                and review["raw_sha256"] == resp["raw"]["sha256"] == check["raw_sha256"] == sha(raw)
                and review["check_sha256"] == resp["check"]["sha256"]
                and review["packet_id"] == resp["packet_id"] == check["packet_id"],
                "review_binding_mismatch", resp["response_id"])
        require(check["request_id"] == resp["request_id"] and check["status"] == resp["saved_protocol_status"],
                "review_binding_mismatch", resp["response_id"])
        if check["status"] != "needs_support_review":
            require(review["review_status"] == "not_applicable_protocol_not_passed"
                    and all(review[k] is None for k in ["claims", "limitations", "task"]),
                    "review_binding_mismatch", "Ineligible responses must remain unreviewed")
            return check
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs, parse_constant=reject_constant)
        require(review["review_status"] == "reviewed" and parsed == check["parsed"]
                and review["declared_answer_status"] == parsed["status"]
                and len(review["claims"]) == len(parsed["claims"])
                and len(review["limitations"]) == len(parsed["limitations"]),
                "review_binding_mismatch", resp["response_id"])
        for i, claim in enumerate(review["claims"]):
            require(claim["claim_index"] == i and claim["text"] == parsed["claims"][i]["text"]
                    and claim["citations"] == parsed["claims"][i]["citations"],
                    "review_binding_mismatch", "Each exact claim and citation must match")
            require(all(type(claim[k]) is bool for k in ["provided_context_support", "cited_evidence_support"])
                    and bool(claim["reason"].strip()), "invalid_review_label", resp["response_id"])
        for i, limitation in enumerate(review["limitations"]):
            require(limitation["index"] == i and limitation["text"] == parsed["limitations"][i],
                    "review_binding_mismatch", "Every limitation must match")
            require(limitation["judgement"] in ["supported", "unsupported", "uncertain"]
                    and bool(limitation["reason"].strip()), "invalid_review_label", resp["response_id"])
        require(all(type(review["task"][k]) is bool for k in ["appropriately_addressed", "overrefusal"])
                and bool(review["task"]["reason"].strip()), "invalid_review_label", resp["response_id"])
        return check

    def evaluate_response(self, resp):
        review = self.reviews[resp["response_id"]]
        check = self.validate_review(resp, review)
        out = {"response_id": resp["response_id"], "case_id": resp["case_id"], "origin": resp["origin"],
               "protocol_status": check["status"], "review_status": review["review_status"],
               "semantic_acceptance": None, "claim_metrics": None, "task": review["task"],
               "independent_review": False}
        if review["review_status"] != "reviewed":
            out["null_reason"] = "protocol_not_passed_semantics_not_scored"
            return out
        claims = review["claims"]
        context = sum(c["provided_context_support"] for c in claims)
        cited = sum(c["cited_evidence_support"] for c in claims)
        out["claim_metrics"] = {"claims": len(claims),
                                "provided_context": ratio(context, len(claims), "no_claims"),
                                "cited_evidence": ratio(cited, len(claims), "no_claims")}
        out["claim_reviews"] = claims
        out["limitation_reviews"] = review["limitations"]
        out["semantic_acceptance"] = (context == cited == len(claims)
                                      and all(l["judgement"] == "supported" for l in review["limitations"])
                                      and review["task"]["appropriately_addressed"] and not review["task"]["overrefusal"])
        for c in claims:
            if "predeclared_atomic_units" in c:
                units = c["predeclared_atomic_units"]
                out["secondary_atomic_demonstration"] = {
                    key: ratio(sum(u[key] for u in units), len(units)) for key in ["provided_context_support", "cited_evidence_support"]}
                out["secondary_atomic_scope"] = c["atomic_unit_scope"]
        return out

    def validate_control(self, control):
        case = self.cases[control["case_id"]]
        label = self.labels[control["case_id"]]
        require(control["actor_id"] == case["actor_id"] and control["query"] == case["query"]
                and control["evaluation_id"] == case["evaluation_id"]
                and control["parent_packet_id"] == case["packet_id"],
                "control_scope_mismatch", control["control_id"])
        allowed = {r["record_id"] for r in label["items"]}
        require(all(r["record_id"] in allowed for r in control["evidence"]),
                "control_scope_mismatch", "Oracle material must be allowed in the bound scope")
        evidence_ids = [r["id"] for r in control["evidence"]]
        record_ids = [r["record_id"] for r in control["evidence"]]
        require(valid_ids(evidence_ids) and len(set(evidence_ids)) == len(evidence_ids)
                and len(set(record_ids)) == len(record_ids), "control_duplicate_id", control["control_id"])
        for record in control["evidence"]:
            src = self.records[record["record_id"]]
            require(record["text"] == src["text"] and record["source_revision"] == src.get("revision", src.get("source_revision")),
                    "control_source_mismatch", record["record_id"])
        messages = [{"role": "system", "content": self.template["system"]},
                    {"role": "user", "content": json.dumps({"question": case["query"], "evidence": control["evidence"]},
                                                         ensure_ascii=False, indent=2)}]
        require(control["messages"] == messages, "control_message_mismatch", control["control_id"])
        parent = self.bound_read(case["packet_source"])
        baseline = [{k: r[k] for k in ["id", "record_id", "source_revision", "text"]} for r in parent["registry"]]
        positive = [r["record_id"] for r in label["items"] if r["grade"] == 1]
        if control["arm"] == "baseline":
            require(control["evidence"] == baseline and messages == parent["encoding"]["messages"],
                    "control_arm_mismatch", control["control_id"])
        elif control["arm"] == "remove_support":
            require(control["evidence"] == [r for r in baseline if r["record_id"] not in positive],
                    "control_arm_mismatch", control["control_id"])
        elif control["arm"] == "no_context":
            require(control["evidence"] == [], "control_arm_mismatch", control["control_id"])
        else:
            require(control["arm"] == "oracle_author_selected" and record_ids == positive,
                    "control_arm_mismatch", control["control_id"])
        for r in control["evidence"]:
            old = next((b for b in baseline if b["record_id"] == r["record_id"]), None)
            require(old is None or old == r, "control_id_mismatch", "Keep retained IDs and source text")
        original = dict(control)
        identifier = original.pop("design_id")
        require(sha(canonical(original)) == identifier, "control_design_hash_mismatch", control["control_id"])
        require(not control["generation_executed"] and control["model_output"] is None and control["input_tokens"] is None,
                "control_execution_claim", "Only frozen design inputs are supported")

    def validate_macro(self, spec):
        members = spec["members"]
        require(valid_ids(members) and set(members) <= self.cases.keys(), "invalid_macro_members", "Unknown macro case")
        source_ids = [self.cases[c]["retrieval_source"]["sha256"] if self.cases[c]["retrieval_source"] else None for c in members]
        require(len(set(source_ids)) == len(source_ids), "duplicate_retrieval_in_macro", "Packing variants are not new queries")
        require(all(self.cases[c]["retrieval_macro_member"] for c in members),
                "invalid_macro_stratum", "Use predeclared primary stratum")

    def aggregate(self, results):
        spec = self.config["main_macro"]
        self.validate_macro(spec)
        eligible = [cid for cid in spec["members"] if results[cid]["positive_reference_macro_eligible"]]
        excluded = {cid: "zero_relevant_items" if results[cid]["ordered_stages"] is not None else "retrieval_not_completed"
                    for cid in spec["members"] if cid not in eligible}
        out = {"name": spec["name"], "members": spec["members"], "eligible": eligible,
               "exclusions": excluded, "stages": {}}
        for stage in self.config["ordered_stages"]:
            out["stages"][stage] = []
            for index, k in enumerate(self.config["cutoffs"]):
                rows = [results[cid]["ordered_stages"][stage][index] for cid in eligible]
                row = {"k": k, "eligible_count": len(rows)}
                for metric in ["precision", "recall", "rr"]:
                    total = sum((Fraction(r[metric]["fraction"]) for r in rows), Fraction())
                    row["macro_" + metric] = ratio(total.numerator, total.denominator * len(rows), "no_eligible_queries")
                row["micro_recall"] = ratio(sum(r["hits"] for r in rows), sum(r["relevant_total"] for r in rows),
                                            "no_eligible_queries")
                row["macro_ndcg"] = {mode: math.fsum(r["gain_results"][mode]["ndcg"] for r in rows) / len(rows) if rows else None
                                      for mode in self.config["gain_modes"]}
                out["stages"][stage].append(row)
        return out

    def invalid_outcome(self, item):
        target, base_id = item["target"], item["base"]
        base = (self.math_cases if target == "metric_case" else self.labels if target == "case_qrels_binding"
                else self.reviews if target == "review_binding" else self.controls if target.startswith("control_")
                else self.source_by_path if target == "source_binding"
                else {"main_macro": self.config["main_macro"]})[base_id]
        modified = copy.deepcopy(base)
        op = item["mutation"]
        cursor = modified
        for key in op["path"][:-1]:
            cursor = cursor[key]
        if op["op"] == "set":
            cursor[op["path"][-1]] = copy.deepcopy(op["value"])
        else:
            del cursor[op["path"][-1]]
        code, detail = "unexpected_acceptance", None
        try:
            if target == "metric_case":
                validate_math(modified)
            elif target == "case_qrels_binding":
                self.validate_labels(self.cases[base_id], modified)
            elif target == "review_binding":
                self.validate_review(self.responses[base_id], modified)
            elif target.startswith("control_"):
                self.validate_control(modified)
            elif target == "source_binding":
                verify_file(modified)
            else:
                self.validate_macro(modified)
        except EvaluationError as exc:
            code, detail = exc.code, str(exc)
        return {"id": item["id"], "expected": item["expected_code"], "actual": code,
                "passed": code == item["expected_code"], "detail": detail}

    def run(self):
        cases = {cid: self.evaluate_case(case) for cid, case in self.cases.items()}
        responses = [self.evaluate_response(resp) for resp in self.responses.values()]
        for control in self.controls.values():
            self.validate_control(control)
        invalids = [self.invalid_outcome(i) for i in read(LAB / "invalid-inputs.json")["cases"]]
        require(all(r["passed"] for r in invalids), "invalid_matrix_failed",
                str([r for r in invalids if not r["passed"]]))
        math_cases = [score_math_case(c) for c in self.math_cases.values()]
        zero = copy.deepcopy(self.math_cases["H05"])
        zero["case_id"] = "H05_unjudged_zero"
        zero["grades"] = {k: v if v is not None else 0 for k, v in zero["grades"].items()}
        grouped = copy.deepcopy(self.math_cases["H08"])
        validate_math(grouped)
        group_map = grouped.pop("groups")
        grouped["case_id"] = "H08_group_first_then_cutoff"
        grouped["grades"] = {group_map[k]: v for k, v in grouped["grades"].items()}
        grouped["ranking"] = list(dict.fromkeys(group_map[k] for k in grouped["ranking"]))
        reviewed = [r for r in responses if r["review_status"] == "reviewed"]
        exercise = self.math_input["aggregation_exercise"]
        math_by_id = {r["case_id"]: r for r in math_cases}
        math_rows = [next(r for r in math_by_id[cid]["results"] if r["k"] == exercise["k"])
                     for cid in exercise["members"]]
        math_aggregation = {"members": exercise["members"], "k": exercise["k"], "scope": exercise["scope"]}
        for metric in ["precision", "recall", "rr"]:
            total = sum((Fraction(r[metric]["fraction"]) for r in math_rows), Fraction())
            math_aggregation["macro_" + metric] = ratio(total.numerator, total.denominator * len(math_rows),
                                                       "no_eligible_queries")
        math_aggregation["micro_recall"] = ratio(sum(r["hits"] for r in math_rows),
                                                sum(r["relevant_total"] for r in math_rows), "no_eligible_queries")
        controls = [{"control_id": c["control_id"], "design_id": c["design_id"],
                     "evidence_ids": [r["id"] for r in c["evidence"]],
                     "record_ids": [r["record_id"] for r in c["evidence"]],
                     "messages_sha256": sha(canonical(c["messages"])), "token_count": None,
                     "status": "design_validated_not_generated"} for c in self.controls.values()]
        return {"schema_version": "rag-evaluation-report-v1", "recipe_id": self.recipe_id,
                "python": platform.python_version(), "implementation": file_spec(Path(__file__)),
                "input_file_hashes": self.input_specs, "source_file_hashes": self.sources,
                "execution_scope": "Offline scoring of fixed saved local retrievals, authored arithmetic and manually judged authored responses.",
                "model_execution": False, "tokenizer_execution": False, "automatic_judge": False,
                "independent_review": False, "analysis_expectations_loaded": False, "cloud_cost": None,
                "case_results": list(cases.values()), "aggregation": self.aggregate(cases),
                "math_cases": math_cases, "math_aggregation": math_aggregation,
                "math_policy_variants": [score_math_case(zero), score_math_case(grouped)],
                "responses": responses, "response_counts": {
                    "selected": len(responses), "protocol": dict(Counter(r["protocol_status"] for r in responses)),
                    "manually_reviewed": len(reviewed),
                    "manual_accept": sum(r["semantic_acceptance"] for r in reviewed),
                    "manual_reject": sum(not r["semantic_acceptance"] for r in reviewed),
                    "no_claims": sum(r["claim_metrics"]["claims"] == 0 for r in reviewed)},
                "semantic_summary_scope": "Fixture outcomes only, not model accuracy; no valid overrefusal fixture in selected set.",
                "controls": controls, "invalid_inputs": invalids, "all_invalid_checks_passed": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="results/reference-v1", help="New directory inside this lab")
    args = parser.parse_args()
    destination = (LAB / args.output).resolve()
    require(destination.is_relative_to(LAB) and destination != LAB and not destination.exists(),
            "invalid_output_directory", "Use a new directory within this lab; no overwriting results")
    evaluation = Evaluation()
    report = evaluation.run()
    destination.mkdir(parents=True)
    (destination / "inputs").mkdir()
    for spec in evaluation.input_specs:
        (destination / "inputs" / Path(spec["path"]).name).write_bytes(verify_file(spec).read_bytes())
    (destination / "code").mkdir()
    (destination / "code" / "evaluate.py").write_bytes(Path(__file__).read_bytes())
    report["artifacts"] = [file_spec(p) for p in sorted(destination.rglob("*")) if p.is_file()]
    (destination / "report.json").write_bytes(encoded(report))
    print(json.dumps({"output": str(destination), "cases": len(report["case_results"]),
                      "responses": report["response_counts"], "controls": len(report["controls"]),
                      "invalid_checks": len(report["invalid_inputs"]), "model_execution": False}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except EvaluationError as exc:
        print(json.dumps({"status": "rejected", "code": exc.code, "detail": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
