"""Verify the pinned assignment, reconstruct all nine minima and compare fitting objectives."""
import argparse
from collections import defaultdict
from hashlib import sha1, sha256
import json
import math
from pathlib import Path
from statistics import mean
from urllib.parse import quote
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = "datawhalechina/diy-llm"
COMMIT = "3afe8d3883167c1417d796f50c24e1f039f34a01"
DIR = "coursework/assignment3-scaling/"
NAMES = ("isoflops_curves.json", "Scaling Law.png", "ckpt/train_ppl.png", "ckpt/val_ppl.png",
         "ckpt/1", "test1.py", "train.py", "CS336_Assignment3_Scaling low.pdf")


def inputs(fetch):
    manifest = json.loads((HERE.parent / "manifests/datawhalechina--diy-llm.json").read_bytes())
    assert (manifest["repository"], manifest["commit"]) == (REPO, COMMIT)
    entries = {r["path"]:r for r in manifest["files"]}
    files, hashes = {}, {}
    for name in NAMES:
        key = DIR + name
        entry = entries[key]
        path = ROOT / ".references" / REPO / key
        if not path.is_file() and fetch:
            with urlopen(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+quote(key),timeout=30) as f:
                data = f.read(entry["bytes"] + 1)
        else:
            data = path.read_bytes()
        assert len(data) == entry["bytes"]
        assert sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == entry["blob_sha"]
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        files[name] = data
        hashes[name] = dict(blob=entry["blob_sha"], sha256=sha256(data).hexdigest(), bytes=len(data))
    return files, hashes


def fit(points):
    # Rescale C and D before solving. For a fixed exponent the scale has a closed form.
    xs = [p["budget"]/1e20 for p in points]
    ys = [p["derived_positions"]/1e9 for p in points]
    def objective(g):
        basis = [x**g for x in xs]
        scale = sum(b*y for b,y in zip(basis,ys)) / sum(b*b for b in basis)
        error = sum((scale*b-y)**2 for b,y in zip(basis,ys))
        return error, scale
    lo, hi = 0., 1.
    for _ in range(85):
        a, b = (2*lo+hi)/3, (lo+2*hi)/3
        if objective(a)[0] < objective(b)[0]:
            hi = b
        else:
            lo = a
    g = (lo+hi)/2
    error, k = objective(g)
    assert error <= min(objective(i/100)[0] for i in range(101))
    lx = list(map(math.log,xs))
    ly = list(map(math.log,ys))
    mx, my = mean(lx), mean(ly)
    g_log = sum((x-mx)*(y-my) for x,y in zip(lx,ly))/sum((x-mx)**2 for x in lx)
    fits = {}
    for key,scale,slope in (("position_residual",k,g),("log_position_residual",math.exp(my-g_log*mx),g_log)):
        fits[key] = dict(exponent=slope, billion_positions_at_1e20=scale,
                         extrapolated_tokens={str(c):scale*1e9*(c/1e20)**slope for c in (1e23,1e24)})
    return fits


def check(fetch=False):
    files, hashes = inputs(fetch)
    groups = defaultdict(list)
    for row in json.loads(files[NAMES[0]]):
        assert set(row)=={"parameters","compute_budget","final_loss"}
        groups[row["compute_budget"]].append(row)
    points = []
    for budget, rows in sorted(groups.items()):
        assert len(rows)==len({r["parameters"] for r in rows})==8
        best, second = sorted(rows, key=lambda r:r["final_loss"])[:2]
        assert best["final_loss"] < second["final_loss"]
        points.append(dict(budget=budget, lowest_sampled_N=best["parameters"],loss=best["final_loss"],
                           next_loss=second["final_loss"],next_N=second["parameters"],
                           derived_positions=budget/(6*best["parameters"])))
    assert len(points)==9 and files["ckpt/1"]==b"\n"
    assert points[7]["lowest_sampled_N"] < points[6]["lowest_sampled_N"]
    fits = fit(points)
    raw_fit = fits["position_residual"]
    assert round(raw_fit["exponent"],3)==.597
    assert [format(d,".2e") for d in raw_fit["extrapolated_tokens"].values()]==["3.37e+11","1.33e+12"]
    return dict(repo=REPO, commit=COMMIT, files=hashes, inputs=72, minima=points, fits=fits,
                scope="题设合成输入。对展示图的两处标注独立复算；没有重训或重新作图。")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    print(json.dumps(check(args.fetch),ensure_ascii=False,indent=2))
