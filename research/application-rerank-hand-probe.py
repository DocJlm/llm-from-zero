"""Compute frozen author examples, independent of any retrieval/model output."""
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "research/application-rerank-hand-inputs.json"
OUT = ROOT / "research/results/application-rerank-hand-v1.json"
assert not OUT.exists()
data = json.loads(INPUT.read_text(encoding="utf-8"))


def fuse(routes, constant):
    contributions = {}
    for route, ids in routes.items():
        assert len(ids) == len(set(ids))
        for rank, doc_id in enumerate(ids, 1):
            contributions.setdefault(doc_id, []).append({"route": route, "rank": rank, "value": Fraction(1, constant + rank)})
    rows = []
    for doc_id, parts in contributions.items():
        total = sum((r["value"] for r in parts), Fraction())
        rows.append({"doc_id": doc_id, "exact": total, "decimal": float(total),
                     "contributions": [{"route": r["route"], "rank": r["rank"], "fraction": str(r["value"])} for r in parts]})
    rows.sort(key=lambda r: (-r["exact"], r["doc_id"]))
    for row in rows:
        row["fraction"] = str(row.pop("exact"))
    return rows


routes = data["routes"]
normal = [{"constant": c, "ranking": fuse(routes, c)} for c in data["constants"]]
duplicated = {**routes, data["duplicate_route_demo"]["new_name"]: routes[data["duplicate_route_demo"]["copies"]]}
duplicate_results = [{"constant": c, "ranking": fuse(duplicated, c)} for c in data["constants"]]
scale = data["scaling_demo"]
alpha = Fraction(str(scale["dense_weight"]))
score_scale = []
for multiplier in scale["sparse_unit_multipliers"]:
    scores = [(1 - alpha) * Fraction(str(s)) * Fraction(str(multiplier)) + alpha * Fraction(str(d))
              for s, d in zip(scale["sparse"], scale["dense"], strict=True)]
    score_scale.append({"sparse_multiplier": multiplier, "scores": {key: str(score) for key, score in zip(scale["document_ids"], scores, strict=True)},
                        "ranking": [key for key, score in sorted(zip(scale["document_ids"], scores), key=lambda r: (-r[1], r[0]))]})
ceiling = data["candidate_ceiling"]
rankings = list(itertools.permutations(ceiling["input_pool"], min(ceiling["final_k"], len(ceiling["input_pool"]))))
best = max(len(set(r) & set(ceiling["relevant"])) for r in rankings)
bce = []
for case in data["bce_examples"]:
    z, y = case["logit"], case["label"]
    p = 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))
    loss = max(z, 0) - y * z + math.log1p(math.exp(-abs(z)))
    bce.append({**case, "sigmoid": p, "stable_loss": loss, "gradient": p - y})
sign = data["single_sided_sign_test_check"]
assert sign["null_win_probability"] == 0.5
tail = Fraction(sum(math.comb(sign["trials"], wins) for wins in range(sign["at_least_wins"], sign["trials"] + 1)), 2 ** sign["trials"])
result = {"scope": data["provenance"], "input_sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest(),
          "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "rrf": normal,
          "duplicate_route": duplicate_results, "score_unit_scaling": score_scale,
          "constant_minmax": {"input": scale["constant_column"], "output": [0, 0], "policy": scale["constant_minmax_policy"]},
          "candidate_ceiling": {"enumerated_rankings": len(rankings), "max_relevant_at_k": best,
                                "relevant_total": len(ceiling["relevant"]), "fraction": str(Fraction(best, len(ceiling["relevant"])))},
          "bce": bce, "simple_sign_tail": {"fraction": str(tail), "decimal": float(tail), "not_author_reproduction": True}}
with OUT.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
