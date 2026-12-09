"""Export per-image reconstruction scores for two independent first-stage training runs."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVALUATION = HERE / "part16-first-stage/evaluation"
PUBLIC = ROOT / "docs/public/labs/first-reconstruction/seed-101-202.csv"


def export():
    fields = ("nearest", "rmse", "accepted", "condition", "detail")
    rows = []
    for route in ("AE", "KL", "VQ"):
        for split, n in (("train",216), ("dev",72), ("combination_holdout",96)):
            views = [json.loads((EVALUATION / f"AR-{route}-{s}" / f"{split}-mode.json").read_bytes()) for s in (101,202)]
            assert len(views[0]) == len(views[1]) == n
            for a, b in zip(*views, strict=True):
                assert a["id"] == b["id"]
                rows.append([route, split, a["id"], *[r[k] for r in (a,b) for k in fields],
                             a["mse"]["all"], b["mse"]["all"]])
    names = ["route", "split", "source_id", *[f"{k}_{s}" for s in (101,202) for k in fields],
             "source_image_mse_101", "source_image_mse_202"]
    assert len(rows) == 1152 and len({(r[0],r[2]) for r in rows}) == 1152
    with PUBLIC.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([names,*rows])
    print(len(rows), PUBLIC)


if __name__ == "__main__":
    export()
