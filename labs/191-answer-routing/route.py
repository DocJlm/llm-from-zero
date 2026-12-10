"""Assign the long checkpoint using only document ID and prefix position, then score the fixed predictions."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def assignments(keys):
    buckets = defaultdict(list)
    for document,position in keys:
        buckets[min(position,32)].append((document,position))
    first, second = set(), set()
    for bucket in buckets.values():
        ordered = sorted(bucket)
        for left,right in zip(ordered[0:-1:2],ordered[1::2],strict=True):
            first.add(left)
            second.add(right)
    return {"all8":set(),"first":first,"second":second,"all32":set(keys)}


def load(path):
    data = json.loads(path.read_bytes())
    if data["plan_sha256"] != sha256((HERE/"plan.json").read_bytes()).hexdigest():
        raise ValueError("measurements and routing plan differ")
    rows = {}
    for item in data["rows"]:
        key = item["document"], item["position"]
        if key in rows or key[1] < 1:
            raise ValueError("duplicate or invalid anchor")
        for limit in (8,32):
            branch = item[str(limit)]
            if branch["length"] != min(key[1], limit) or not math.isfinite(branch["nll"]):
                raise ValueError("invalid branch measurements")
        rows[key] = item
    if not rows:
        raise ValueError("empty measurements")
    return rows, data["unknown_id"]


def summarize(rows, long, unknown_id):
    losses = []
    hits = unknown = positions = square = 0
    for key, row in rows.items():
        branch = row["32" if key in long else "8"]
        losses.append(branch["nll"])
        hits += branch["prediction"] == row["target"]
        unknown += row["target"] == unknown_id
        positions += branch["length"]
        square += branch["length"]**2
    return dict(targets=len(rows), unknown=unknown, long_calls=len(long), hits=hits,
                mean_nll=math.fsum(losses)/len(rows), input_positions=positions, dense_score_cells=square)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows",type=Path,default=HERE/"rows.json",help="use reference or recomputed rows")
    parser.add_argument("--show",nargs=2,metavar=("DOCUMENT","POSITION"))
    args=parser.parse_args()
    rows,unknown=load(args.rows)
    routes=assignments(rows.keys())
    if args.show:
        try:
            key=args.show[0],int(args.show[1])
            item=rows[key]
        except (ValueError,KeyError):
            parser.error("unknown document or target position")
        result=dict(anchor=item,chosen={name:32 if key in long else 8 for name,long in routes.items()})
    else:
        result={name:summarize(rows,long,unknown) for name,long in routes.items()}
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
