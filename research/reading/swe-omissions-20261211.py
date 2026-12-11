"""Compare the 11 IDs across 44 public outcomes, 42 available reports and four image-test logs."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
from urllib.request import urlopen

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "research/manifests/swe-omissions-20261211.json"
CACHE = ROOT / ".references/swe-omissions-20261211"
MATPLOT = "matplotlib__matplotlib-20488"
F2P, P2P = "FAIL_TO_PASS", "PASS_TO_PASS"


def obtain(cache, fetch):
    manifest = json.loads(SOURCE.read_bytes())
    assert len(manifest["files"]) == 46 and len(manifest["missing"]) == 2
    assert sum(r["bytes"] for r in manifest["files"]) == manifest["total_bytes"] == 797986

    def one(r):
        name = r["path"]
        assert name.startswith("verified/") and ".." not in name
        assert r["url"] == "https://swe-bench-submissions.s3.amazonaws.com/"+name
        path = cache/name
        if r["status"] == 404:
            # This is a recorded absence, not a claim about availability on a later date.
            assert "sha256" not in r and not path.exists()
            return name, None
        assert r["status"] == 200
        if fetch and not path.exists():
            with urlopen(r["url"], timeout=35) as response:
                assert response.status == 200
                raw = response.read(r["bytes"]+1)
        else:
            raw = path.read_bytes()
        assert len(raw) == r["bytes"] and sha256(raw).hexdigest() == r["sha256"], name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        return name, raw

    with ThreadPoolExecutor(max_workers=4) as pool:
        files = dict(pool.map(one, manifest["files"]+manifest["missing"]))
    assert len(files) == 48
    return files


def image_lines(raw):
    lines = raw.decode().splitlines()
    def find(token):
        line, = [i for i, s in enumerate(lines, 1) if token in s]
        return line
    pos = [find(k) for k in ["def test_https_imread_smoketest():", "mimage.imread('https://matplotlib.org/1.5.0/_static/logo2.png')",
                              "E       urllib.error.HTTPError: HTTP Error 403: Forbidden",
                              "FAILED lib/matplotlib/tests/test_image.py::test_https_imread_smoketest"]]
    assert pos == sorted(pos)
    return pos


def check(cache, fetch, dataset, submission_cache):
    tools = run_path(str(Path(__file__).with_name("claude-swe-20261211.py")))
    source = json.loads(tools["SOURCES"].read_bytes())
    assert sha256(dataset.read_bytes()).hexdigest() == source["benchmark"]["sha256"]
    ids = source["excluded_by_sonnet37"]
    table = pq.read_table(dataset, columns=["instance_id", F2P, P2P], filters=[("instance_id", "in", ids)])
    rows = {row["instance_id"]: row for row in table.to_pylist()}
    assert len(table) == len(rows) == len(ids) == 11
    outputs = obtain(cache, fetch)
    entries = {r["path"]:r for r in source["artifacts"]}
    runs, labels = {}, Counter()
    for model, run in tools["RUNS"].items():
        def blob(name):
            key = f"evaluation/verified/{run}/"+name
            return tools["obtain"](submission_cache/key, entries[key], False)
        outcomes = json.loads(blob("results/results.json"))
        path = re.search(r"logs: s3://swe-bench-submissions/(\S+)", blob("metadata.yaml").decode())[1]
        assert path == f"verified/{run}/logs"
        reports = {}
        for issue in ids:
            key = path+"/"+issue
            raw = outputs.pop(key+"/report.json")
            choice = [tag for tag, values in outcomes.items() if issue in values]
            assert len(choice) <= 1
            item = dict(listed=choice, resolved=issue in outcomes["resolved"])
            if raw is None:
                assert choice in [["no_generation"], ["no_logs"]]
                label = choice[0]
            else:
                obj = json.loads(raw)
                r = obj.get(issue, obj)
                assert r["patch_exists"] and not r["patch_is_None"] and r["resolved"] == item["resolved"]
                assert choice == (["resolved"] if r["resolved"] else [])
                if r["patch_successfully_applied"]:
                    groups = r["tests_status"]
                    for t in [F2P, P2P]:
                        wins, losses = groups[t]["success"], groups[t]["failure"]
                        expected = json.loads(rows[issue][t])
                        assert sorted(wins+losses) == sorted(expected)
                        item[t] = [len(wins), len(losses)]
                    assert item[F2P][0]+item[F2P][1] > 0
                    a, b = item[F2P][1], item[P2P][1]
                    assert r["resolved"] == (a == b == 0)
                    label = ("both_fail" if a else "regression_only") if b else ("repair_only" if a else "resolved")
                    if issue == MATPLOT:
                        assert item[F2P] == [1, 0] and item[P2P] == [110, 1]
                        assert groups[P2P]["failure"] == ["lib/matplotlib/tests/test_image.py::test_https_imread_smoketest"]
                        assert groups[F2P]["success"] == ["lib/matplotlib/tests/test_image.py::test_huge_range_log[png--1]"]
                        item["log_lines"] = image_lines(outputs.pop(key+"/test_output.txt"))
                else:
                    assert not r["resolved"] and "tests_status" not in r
                    label = "no_test_table"
            item["label"] = label
            labels[label] += 1
            reports[issue] = item
        solved = sum(r["resolved"] for r in reports.values())
        assert solved == len(set(ids).intersection(outcomes["resolved"]))
        runs[model] = dict(total=len(outcomes["resolved"]), on_eleven=solved, retained=len(outcomes["resolved"])-solved,
                           reports=reports)
    assert not outputs and sum(labels.values()) == 44
    assert [r["on_eleven"] for r in runs.values()] == [5, 5, 5, 4]
    return dict(manifest=sha256(SOURCE.read_bytes()).hexdigest(), inputs=sha256(tools["SOURCES"].read_bytes()).hexdigest(),
                scope="Fixed public submissions only. No internal evaluation, gold patch replay, network diagnosis "
                      "or reclassification of scores.", labels=dict(sorted(labels.items())), submissions=runs)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--dataset", type=Path, default=ROOT/".references/devstral-20261108/verified-test.parquet")
    parser.add_argument("--submissions", type=Path, default=ROOT/".references/claude-swe-20261211")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()
    result = check(args.cache, args.fetch, args.dataset, args.submissions)
    args.output.write_bytes((json.dumps(result, indent=2)+"\n").encode())
    print(result["labels"])
    for model, r in result["submissions"].items():
        print(model, r["on_eleven"], r["retained"], r["reports"][MATPLOT]["log_lines"])
