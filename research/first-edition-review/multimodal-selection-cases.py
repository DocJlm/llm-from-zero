"""Finite analytic examples for the per-checkpoint comparison, without running a model."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()/"labs/113-unified-multimodal"))
from b_select_complete_v1 import eligible_key


def metrics(scores, mse):
    tasks = {k: {"success_rate_all":v} for k,v in zip("QGE",scores,strict=True)}
    tasks["R"] = dict(requests=96, format_valid=96, mse_count=96, mse_mean_given_format=mse)
    return {"tasks":tasks}


basic = metrics([0.5, 0.5, 0.5], 0.125)
better_mean = metrics([0.5, 0.75, 0.75], 0.5)
examples = [
    ("weakest task", basic, 400, metrics([1.0, 0.25, 1.0], 0), 200),
    ("mean at equal minimum", better_mean, 400, basic, 200),
    ("error at equal task rates", basic, 400, metrics([0.5]*3, 0.25), 200),
    ("earlier equal result", basic, 200, basic, 400),
]
wins = {}
for reason, left, lstep, right, rstep in examples:
    left_key = eligible_key(left, lstep)
    right_key = eligible_key(right, rstep)
    assert left_key > right_key, reason
    wins[reason] = [left_key, right_key]
rejections = []
for field in ("requests", "format_valid", "mse_count"):
    incomplete = metrics([1]*3, 0)
    incomplete["tasks"]["R"][field] = 95
    try:
        eligible_key(incomplete, 200)
    except ValueError as error:
        assert "R must have 96" in str(error)
        rejections.append(field)
    else:
        raise AssertionError(field)
print(json.dumps(dict(synthetic=True, wins=wins, rejected_incomplete=rejections)))
