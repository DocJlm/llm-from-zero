"""Compute only ten precommitted authored ranking examples; no models or judges."""
from collections import Counter
import copy
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "research/reading/application-rag-eval-hand-inputs.json"
OUTPUT = ROOT / "research/results/application-rag-eval-hand-v1.json"


def binding(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def rational(value):
    return None if value is None else {"fraction": str(value), "float": float(value)}


def score(row, threshold=1, unjudged_zero=False):
    grades, ranking = copy.deepcopy(row["grades"]), list(row["ranking"])
    if len(set(ranking)) != len(ranking):
        return {"status": "duplicate_id_rejected"}
    if not set(ranking) <= grades.keys():
        return {"status": "unknown_id_rejected", "ids": sorted(set(ranking) - grades.keys())}
    missing = [key for key, grade in grades.items() if grade is None]
    if missing and not unjudged_zero:
        return {"status": "unjudged_labels", "ids": missing, "scalar_metrics": None}
    for key in missing:
        grades[key] = 0
    positive = {key for key, grade in grades.items() if grade >= threshold}
    # Only the ideal list is sorted by grades. The system list stays untouched.
    ideal = sorted(grades, key=lambda key: (-grades[key], key))
    results = []
    for k in row["cutoffs"]:
        selected = ranking[:k]
        relevant_ranks = [i for i, key in enumerate(selected, 1) if key in positive]
        hits = len(relevant_ranks)
        precision = Fraction(hits, k)
        recall = Fraction(hits, len(positive)) if positive else None
        rr = Fraction(1, relevant_ranks[0]) if relevant_ranks else Fraction(0)
        item = {
            "k": k, "ranking_prefix": selected, "retrieved_count": len(selected),
            "missing_tail_positions": max(0, k - len(selected)),
            "binary_threshold": threshold, "hits": hits, "relevant_total": len(positive),
            "relevant_ids": sorted(positive), "precision": rational(precision),
            "recall": rational(recall), "rr": rational(rr),
            "recall_null_reason": "zero_relevant_items" if not positive else None,
            "answerable_retrieval_macro_eligible": bool(positive), "gain_results": {},
        }
        for mode in ("exp2_minus_one", "linear"):
            def gain(grade):
                return 2 ** grade - 1 if mode == "exp2_minus_one" else grade

            def terms(ids):
                return [{"rank": rank, "id": key, "grade": grades[key], "gain": gain(grades[key]),
                         "discount_denominator": math.log2(rank + 1),
                         "contribution": gain(grades[key]) / math.log2(rank + 1)}
                        for rank, key in enumerate(ids, 1)]
            actual_terms, ideal_terms = terms(selected), terms(ideal[:k])
            dcg = math.fsum(x["contribution"] for x in actual_terms)
            idcg = math.fsum(x["contribution"] for x in ideal_terms)
            ndcg = dcg / idcg if idcg > 0 else None
            with localcontext() as ctx:
                ctx.prec = 80
                log_two = Decimal(2).ln()
                def precise(ids):
                    return sum((Decimal(gain(grades[key])) * log_two / Decimal(rank + 1).ln()
                                for rank, key in enumerate(ids, 1)), Decimal(0))
                exact_dcg, exact_idcg = precise(selected), precise(ideal[:k])
                exact_ndcg = exact_dcg / exact_idcg if exact_idcg > 0 else None
                error = abs(ndcg - float(exact_ndcg)) if ndcg is not None else None
                assert error is None or error < 1e-12
                assert ndcg is None or -1e-12 <= ndcg <= 1 + 1e-12
                item["gain_results"][mode] = {
                    "dcg": dcg, "idcg": idcg, "ndcg": ndcg,
                    "null_reason": "zero_ideal_gain" if ndcg is None else None,
                    "terms": actual_terms, "ideal_terms": ideal_terms,
                    "decimal80": {"dcg": str(exact_dcg), "idcg": str(exact_idcg),
                                  "ndcg": str(exact_ndcg) if exact_ndcg is not None else None},
                    "float_vs_decimal_absolute_error": error,
                }
        results.append(item)
    return {"status": "scored_under_unjudged_zero_policy" if missing else "scored",
            "binary_threshold": threshold, "analysis_grades": grades,
            "original_unjudged_ids": missing, "ranking": ranking, "results": results}


def group_case(row):
    groups, grades = row["groups"], row["grades"]
    grouped_grades = {}
    for key, group in groups.items():
        if group in grouped_grades:
            assert grouped_grades[group] == grades[key], "Inconsistent within-group grades"
        grouped_grades[group] = grades[key]
    ranking = list(dict.fromkeys(groups[key] for key in row["ranking"]))
    return {"grades": grouped_grades, "ranking": ranking, "cutoffs": row["cutoffs"]}


def at(result, k):
    return next(r for r in result["results"] if r["k"] == k)


frozen = json.loads((ROOT / "research/application-rag-eval-hand-freeze.json").read_bytes())
assert binding(INPUT) == frozen["input"]
assert not OUTPUT.exists()
data = json.loads(INPUT.read_bytes())
records, by_id = [], {}
for row in data["cases"]:
    threshold = row.get("binary_relevance_threshold", data["default_recipe"]["binary_relevance_threshold"])
    result = score(row, threshold)
    if row.get("expected_status"):
        assert result["status"] == row["expected_status"]
    extra = {}
    if row.get("additional_policy_demonstration"):
        extra["unjudged_zero_policy"] = score(row, threshold, unjudged_zero=True)
    if row.get("groups"):
        extra["original_group_unit"] = score(group_case(row), threshold)
    record = {"case_id": row["case_id"], "purpose": row["purpose"], **result, "separate_variants": extra}
    records.append(record)
    by_id[row["case_id"]] = record

# Known rational invariants provide checks separate from the printed decimals.
assert at(by_id["H01"], 3)["precision"]["fraction"] == "2/3"
assert at(by_id["H01"], 3)["recall"]["fraction"] == "2/3"
assert at(by_id["H01"], 3)["rr"]["fraction"] == "1/2"
assert at(by_id["H02"], 3)["precision"]["fraction"] == "1/3"
assert at(by_id["H02"], 3)["recall"]["fraction"] == "1"
assert at(by_id["H03"], 3)["recall"] is None
assert at(by_id["H03"], 3)["rr"]["fraction"] == "0"
assert all(v["ndcg"] is None for v in at(by_id["H03"], 3)["gain_results"].values())
assert at(by_id["H04"], 3)["recall"]["fraction"] == "0"
assert all(v["ndcg"] == 0 for v in at(by_id["H04"], 3)["gain_results"].values())
assert by_id["H05"]["status"] == "unjudged_labels"
assert at(by_id["H08"], 2)["recall"]["fraction"] == "2/3"
assert at(by_id["H08"]["separate_variants"]["original_group_unit"], 2)["recall"]["fraction"] == "1/2"
assert at(by_id["H10"], 1)["rr"]["fraction"] == "0"
assert math.isclose(at(by_id["H10"], 1)["gain_results"]["exp2_minus_one"]["ndcg"], 1/7)

members, k = data["aggregation_exercise"]["members"], data["aggregation_exercise"]["k"]
selected = [at(by_id[key], k) for key in members]
assert all(row["answerable_retrieval_macro_eligible"] for row in selected)
macro = {metric: sum((Fraction(row[metric]["fraction"]) for row in selected), Fraction()) / len(selected)
         for metric in ("precision", "recall", "rr")}
micro_recall = Fraction(sum(row["hits"] for row in selected), sum(row["relevant_total"] for row in selected))
assert macro == {"precision": Fraction(1, 2), "recall": Fraction(5, 6), "rr": Fraction(3, 4)}
assert micro_recall == Fraction(3, 4)
errors = []
for row in records:
    for variant in [row, *row["separate_variants"].values()]:
        for cutoff in variant.get("results", []):
            errors.extend(g["float_vs_decimal_absolute_error"] for g in cutoff["gain_results"].values()
                          if g["float_vs_decimal_absolute_error"] is not None)
result = {
    "date": datetime.now(timezone.utc).isoformat(), "input": binding(INPUT),
    "inputs_precommitted": "f4548fb", "script": binding(Path(__file__)),
    "python": platform.python_version(), "cases": records,
    "aggregation": {"members": members, "k": k, "eligible_queries": len(selected),
                    "macro": {key: rational(value) for key, value in macro.items()},
                    "micro_recall": rational(micro_recall),
                    "micro_hits": sum(row["hits"] for row in selected),
                    "micro_relevant_total": sum(row["relevant_total"] for row in selected)},
    "checks": {"all_passed": True, "decimal_precision": 80,
               "float_vs_decimal_max_absolute_error": max(errors), "status_counts": dict(Counter(r["status"] for r in records))},
    "scope": "Deterministic authored arithmetic only, not empirical model quality.",
    "model_execution": False, "tokenizer_execution": False, "trec_eval_execution": False, "judge_execution": False,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with OUTPUT.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
print(json.dumps({"checks": result["checks"], "aggregation": result["aggregation"],
                  "H01_at3": {mode: values["ndcg"] for mode, values in at(by_id["H01"], 3)["gain_results"].items()},
                  "output": binding(OUTPUT)}, ensure_ascii=False, indent=2))
