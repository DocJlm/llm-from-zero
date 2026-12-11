"""Pair four published submissions by issue ID, or read their small offline histogram."""
import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
READING = ROOT / "research/reading"
DATA = HERE / "verified-counts.json"
CACHE = ROOT / ".references/claude-swe-20261211"
MODELS = ["sonnet35", "sonnet37", "opus4", "sonnet4"]
SCOPES = {"all": 500, "omit": 489, "fail": 500, "long": 45}


def pair(data, left, right, scope):
    i, j = data["models"].index(left), data["models"].index(right)
    result = Counter({"11": 0, "10": 0, "01": 0, "00": 0})
    for group, histogram in data["groups"].items():
        if scope == "long" and group != "long":
            continue
        for mask, count in histogram.items():
            label = mask[i] + mask[j]
            if group == "excluded":
                if scope == "omit":
                    continue
                if scope == "fail":
                    label = "00"
            result[label] += count
    assert sum(result.values()) == SCOPES[scope]
    both, one, other, neither = (result[key] for key in ("11", "10", "01", "00"))
    return dict(both=both, left_only=one, right_only=other, neither=neither,
                left=both+one, right=both+other, different=one+other, gap=one-other,
                total=SCOPES[scope])


def check(data, report):
    assert data["models"] == MODELS and set(data["groups"]) == {"other", "excluded", "long"}
    for group, n in [("other", 444), ("excluded", 11), ("long", 45)]:
        hist = data["groups"][group]
        assert all(len(k) == 4 and set(k) <= {"0", "1"} and type(v) is int and v > 0
                   for k, v in hist.items())
        assert sum(hist.values()) == n
    for (a, b), scope in product(combinations(MODELS, 2), SCOPES):
        p = pair(data, a, b, scope)
        for side, name in [("left", a), ("right", b)]:
            field = {"all": "resolved", "omit": "subset_resolved", "fail": "subset_resolved",
                     "long": "public_long_task_hits"}[scope]
            assert p[side] == report["runs"][name][field]
        expected = report["paired"].get(a+"_vs_"+b)
        if expected and scope == "all":
            assert all(p[k] == g["count"] for k, g in expected.items())


def recount(cache, fetch):
    # Download and validate the fixed data only. Never import or execute a patch.
    import pyarrow.parquet as pq

    archive = run_path(str(READING / "claude-swe-20261211.py"))
    audit = run_path(str(READING / "swe-test-scope-20261211.py"))
    report = archive["measure"](cache, fetch=fetch, check_text=False)
    assert report == json.loads((READING / "claude-swe-20261211.json").read_bytes())
    benchmark = cache / "verified-test.parquet"
    if not benchmark.exists() and cache == CACHE:
        benchmark = audit["BENCHMARK"]
    cases = audit["inspect"](benchmark, cache)
    assert cases == json.loads((READING / "swe-test-scope-20261211.json").read_bytes())
    manifest = json.loads(archive["SOURCES"].read_bytes())
    exclude = set(manifest["excluded_by_sonnet37"])
    rows = pq.read_table(benchmark, columns=["instance_id", "difficulty"]).to_pylist()
    universe = {r["instance_id"] for r in rows}
    long = {r["instance_id"] for r in rows if r["difficulty"] in ("1-4 hours", ">4 hours")}
    assert len(universe) == 500 and exclude <= universe and exclude.isdisjoint(long)
    hits = {}
    for model in MODELS:
        path = cache / "evaluation/verified" / archive["RUNS"][model] / "results/results.json"
        hits[model] = set(json.loads(path.read_bytes())["resolved"])
    groups = {"other": universe - long - exclude, "excluded": exclude, "long": long}
    histograms = {}
    for group, ids in groups.items():
        masks = ("".join("1" if issue in hits[model] else "0" for model in MODELS) for issue in ids)
        histograms[group] = dict(sorted(Counter(masks).items()))
    data = dict(models=MODELS, groups=histograms)
    check(data, report)
    # Independent set operations on the source IDs check every bin, including the 11 failures.
    for (a, b), scope in product(combinations(MODELS, 2), SCOPES):
        keep = {"all": universe, "omit": universe-exclude, "fail": universe-exclude, "long": long}[scope]
        x, y = hits[a] & keep, hits[b] & keep
        denominator = universe if scope == "fail" else keep
        expected = [len(x & y), len(x - y), len(y - x), len(denominator - (x | y))]
        p = pair(data, a, b, scope)
        assert [p[k] for k in ("both", "left_only", "right_only", "neither")] == expected
    return data


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", choices=MODELS, nargs=2, default=["opus4", "sonnet4"])
    parser.add_argument("--scope", choices=SCOPES, default="all")
    parser.add_argument("--cache", type=Path, default=CACHE)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--fetch", action="store_true", help="Fetch missing files, then recount")
    actions.add_argument("--recount", action="store_true", help="Recount from cached data, offline")
    args = parser.parse_args()
    if args.pair[0] == args.pair[1]:
        parser.error("Choose two different submissions.")
    data = json.loads(DATA.read_bytes())
    check(data, json.loads((READING / "claude-swe-20261211.json").read_bytes()))
    if args.fetch or args.recount:
        assert recount(args.cache, args.fetch) == data, "Histogram differs from source files"
        print("Verified 12 files, 24 comparisons and 2 issue records.")
    print(json.dumps(pair(data, *args.pair, args.scope)))


if __name__ == "__main__":
    main()
