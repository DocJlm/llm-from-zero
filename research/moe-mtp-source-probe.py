"""Exact arithmetic checks motivated by source reading, not a model experiment."""
from fractions import Fraction as F
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
rows = [[F(260,1000),F(222,1000),F(259,1000),F(259,1000)],
        [F(222,1000),F(260,1000),F(259,1000),F(259,1000)]]
assert all(sum(row) == 1 for row in rows)
winners = [max(range(4), key=lambda i: p[i]) for p in rows]
f = [F(winners.count(i), len(rows)) for i in range(4)]
p = [sum(row[i] for row in rows)/len(rows) for i in range(4)]
loss_without_alpha = 4*sum(fi*pi for fi,pi in zip(f,p))
assert winners == [0,1] and loss_without_alpha == F(241,250) < 1
ids = [0,0,0,1,1,2]
count = [0,0,0]
exclusive, inclusive = [], []
for e in ids:
    exclusive.append(count[e])
    count[e] += 1
    inclusive.append(count[e])
assert sum(i < 2 for i in exclusive) == 5
assert sum(i < 2 for i in inclusive) == 3
report = {"scope": "exact source counterexamples; no training or upstream execution",
          "auxiliary_counterexample": {"probabilities": [[str(x) for x in r] for r in rows],
             "winners": winners, "fractions": [str(x) for x in f], "mean_probabilities": [str(x) for x in p],
             "loss_divided_by_alpha": str(loss_without_alpha), "uniform_f_and_P_value": "1",
             "conclusion": "this scalar is not a guaranteed global imbalance ordering"},
          "capacity": {"expert_ids": ids, "capacity": 2, "exclusive_positions": exclusive,
                       "inclusive_positions": inclusive, "correct_accepted": 5, "naive_pseudocode_accepted": 3}}
target = ROOT / "research/reading/moe-mtp-source-probe.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
print(json.dumps(report, ensure_ascii=False, indent=2))
