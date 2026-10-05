"""Check a complete authored token corpus against independently reduced hand expressions.

This is a formula probe, not Lab88, a tokenizer test, Lucene execution or model evaluation.
"""
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[1]


def save_new(name, value):
    with (ROOT / name).open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


original = {
    "origin": "book_author_original_explicit_token_sequences",
    "scope": "complete four-document arithmetic example; not current Lab87 records or a Chinese segmentation result",
    "documents": [
        {"doc_id": "D1", "tokens": ["更新", "次数"]},
        {"doc_id": "D2", "tokens": ["更新", "更新", "更新", "次数"]},
        {"doc_id": "D3", "tokens": ["学习率", "初值"]},
        {"doc_id": "D4", "tokens": ["更新", "说明", "说明", "说明"]},
    ],
    "query_tokens": ["更新", "次数"],
    "parameters": {"k1": 1.2, "b": 0.75, "log": "natural", "query_duplicates": "unique_terms_once"},
    "hand_counts": {"N": 4, "lengths": [2, 4, 2, 4], "average_length": 3,
                    "df": {"更新": 3, "次数": 2, "学习率": 1, "初值": 1, "说明": 1}},
    "hand_tf_factors": {"D1": {"更新": [22, 19], "次数": [22, 19]},
                        "D2": {"更新": [22, 15], "次数": [22, 25]},
                        "D3": {"更新": [0, 1], "次数": [0, 1]},
                        "D4": {"更新": [22, 25], "次数": [0, 1]}},
    "hand_idf_arguments_positive": {"更新": [10, 7], "次数": [2, 1]},
    "hand_idf_arguments_rsj": {"更新": [3, 7], "次数": [1, 1]},
    "expected_positive_matched_order": ["D1", "D2", "D4"],
    "expected_rsj_matched_order": ["D4", "D1", "D2"],
    "no_hit_document": "D3",
}
save_new("research/reading/application-sparse-hand-example.json", original)
counts = [Counter(doc["tokens"]) for doc in original["documents"]]
lengths = [sum(row.values()) for row in counts]
df = Counter(term for row in counts for term in row)
N = len(counts)
average = sum(lengths) / N
assert (N, lengths, average, dict(df)) == (
    original["hand_counts"]["N"], original["hand_counts"]["lengths"],
    original["hand_counts"]["average_length"], original["hand_counts"]["df"])
k1, b = original["parameters"]["k1"], original["parameters"]["b"]
rows = []
for doc, term_counts, length in zip(original["documents"], counts, lengths):
    contributions = []
    for term in dict.fromkeys(original["query_tokens"]):
        frequency = term_counts[term]
        B = (1 - b) + b * length / average
        factor = frequency * (k1 + 1) / (frequency + k1 * B)
        hand_factor = float(Fraction(*original["hand_tf_factors"][doc["doc_id"]][term]))
        assert math.isclose(factor, hand_factor, rel_tol=1e-14, abs_tol=1e-14)
        ratio = (N - df[term] + 0.5) / (df[term] + 0.5)
        positive = math.log1p(ratio)
        rsj = math.log(ratio)
        hand_positive = math.log(float(Fraction(*original["hand_idf_arguments_positive"][term])))
        hand_rsj = math.log(float(Fraction(*original["hand_idf_arguments_rsj"][term])))
        assert math.isclose(positive, hand_positive, rel_tol=1e-14, abs_tol=1e-14)
        assert math.isclose(rsj, hand_rsj, rel_tol=1e-14, abs_tol=1e-14)
        contributions.append({"term": term, "tf": frequency, "df": df[term], "length_normalizer": B,
                              "tf_factor": factor, "hand_tf_factor": hand_factor,
                              "idf_positive": positive, "idf_rsj": rsj,
                              "positive_contribution": positive * factor, "rsj_contribution": rsj * factor})
    rows.append({"doc_id": doc["doc_id"], "length": length, "matched": any(c["tf"] for c in contributions),
                 "contributions": contributions, "positive_score": sum(c["positive_contribution"] for c in contributions),
                 "rsj_score": sum(c["rsj_contribution"] for c in contributions)})
matched = [row for row in rows if row["matched"]]
positive_order = [row["doc_id"] for row in sorted(matched, key=lambda r: (-r["positive_score"], r["doc_id"]))]
rsj_order = [row["doc_id"] for row in sorted(matched, key=lambda r: (-r["rsj_score"], r["doc_id"]))]
assert positive_order == original["expected_positive_matched_order"]
assert rsj_order == original["expected_rsj_matched_order"]
without_constant = {row["doc_id"]: row["positive_score"] / (k1 + 1) for row in rows}
constant_order = [row["doc_id"] for row in sorted(matched, key=lambda r: (-without_constant[r["doc_id"]], r["doc_id"]))]
assert constant_order == positive_order
above_one_scaled = [row["doc_id"] for row in rows if row["positive_score"] >= 1]
above_one_unscaled = [row["doc_id"] for row in rows if without_constant[row["doc_id"]] >= 1]
assert above_one_scaled == ["D1", "D2"] and above_one_unscaled == []
result = {
    "all_passed": True, "scope": "authored token corpus arithmetic only; no tokenizer, inverted index, Lucene or model run",
    "python": platform.python_version(), "rows": rows,
    "positive_matched_order": positive_order, "rsj_matched_order": rsj_order,
    "constant_free_matched_order": constant_order, "constant_free_scores": without_constant,
    "threshold_one_scaled": above_one_scaled, "threshold_one_constant_free": above_one_unscaled,
    "notes": [
        "Both corpus and exact reduced fractions were authored before calculation in this script.",
        "Changing IDF is not merely a positive common multiplier; the matched order changes in this complete corpus.",
        "Dropping k1+1 with fixed k1 preserves these ranks but not a fixed score threshold.",
        "D3 has no matching query term and is excluded, not inserted as a fabricated zero-score hit.",
        "The constant-free algebra is not an exact Lucene execution: field norms, float precision, boosts and query semantics are not reproduced.",
    ],
}
save_new("research/application-sparse-formula-probe-v1.json", result)
print(json.dumps({"all_passed": True, "scores": [{k: row[k] for k in ["doc_id", "positive_score", "rsj_score"]} for row in rows],
                  "positive_order": positive_order, "rsj_order": rsj_order,
                  "threshold_one_scaled": above_one_scaled, "threshold_one_constant_free": above_one_unscaled},
                 ensure_ascii=False, indent=2))
