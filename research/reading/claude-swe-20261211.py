"""Recount the frozen Verified submissions with a common denominator and exact issue IDs."""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/claude-swe-20261211"
SOURCES = ROOT / "research/manifests/claude-swe-20261211.json"
RUNS = {
    "sonnet35": "20241022_tools_claude-3-5-sonnet-updated",
    "sonnet37": "20250224_tools_claude-3-7-sonnet",
    "opus4": "20250522_tools_claude-4-opus",
    "sonnet4": "20250522_tools_claude-4-sonnet",
}


def verify(raw, obj):
    if len(raw) != obj["bytes"] or sha256(raw).hexdigest() != obj["sha256"]:
        raise ValueError(f"Unexpected bytes for {obj['url']}")
    if "blob" in obj:
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == obj["blob"]
    return raw


def obtain(path, obj, fetch):
    if path.is_file():
        return verify(path.read_bytes(), obj)
    if not fetch:
        raise FileNotFoundError(f"Missing {path}. Use --fetch to download the frozen inputs.")
    url = obj["url"].replace("https://github.com/SWE-bench/experiments/blob/",
                             "https://raw.githubusercontent.com/SWE-bench/experiments/")
    with urlopen(url, timeout=45) as response:
        raw = verify(response.read(obj["bytes"] + 1), obj)
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(raw)
    try:
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return raw


def possible_counts(shown, n):
    # A single unweighted count rounded half-up to the displayed tenth of a percent.
    center = Decimal(str(shown))
    half = Decimal("0.05")
    return [k for k in range(n + 1) if (center - half) * n <= k * 100 < (center + half) * n]


def check_web_extracts(manifest):
    extracts = {}
    for item in manifest["readings"]:
        text = (CACHE / item["local"]).read_bytes()
        assert sha256(text).hexdigest() == item["extracted_text_sha256"]
        extracts[item["local"]] = text.decode()
    notes = extracts["sonnet37.html.txt"]
    assert re.findall(r"^L\d+:\s*\* ([\w-]+__[\w-]+-\d+)\s*$", notes, re.M) == manifest["excluded_by_sonnet37"]
    for single, high in manifest["release_table"].values():
        assert f"{single}% / {high}%" in extracts["scores.txt"]


def measure(cache=CACHE, fetch=False, check_text=True):
    manifest = json.loads(SOURCES.read_bytes())
    if check_text:
        check_web_extracts(manifest)
    data = cache / "verified-test.parquet"
    previous = ROOT / ".references/devstral-20261108/verified-test.parquet"
    if cache == CACHE and not data.exists() and not fetch and previous.is_file():
        data = previous
    obtain(data, manifest["benchmark"], fetch)
    columns = pq.read_table(data, columns=["instance_id", "repo", "difficulty"]).to_pylist()
    by_id = {row["instance_id"]: row["repo"] for row in columns}
    assert len(columns) == len(by_id) == 500
    excluded = set(manifest["excluded_by_sonnet37"])
    assert len(excluded) == len(manifest["excluded_by_sonnet37"]) == 11 and excluded <= by_id.keys()
    durations = Counter(row["difficulty"] for row in columns)
    long_tasks = {r["instance_id"] for r in columns if r["difficulty"] in ("1-4 hours", ">4 hours")}
    assert len(long_tasks) == 45 and long_tasks.isdisjoint(excluded)
    paths = {item["path"]: item for item in manifest["artifacts"]}
    assert len(paths) == len(manifest["artifacts"]) == 11
    content = {path: obtain(cache / path, item, fetch) for path, item in paths.items()}
    resolved, runs = {}, {}
    for model, run in RUNS.items():
        base = "evaluation/verified/" + run + "/"
        meta = content[base + "metadata.yaml"].decode()
        attempts, = [line.split(": ")[1] for line in meta.splitlines() if line.strip().startswith("attempts: ")]
        raw = json.loads(content[base + "results/results.json"])
        for group in raw.values():
            assert len(group) == len(set(group)) and set(group) <= by_id.keys()
        hits = set(raw["resolved"])
        resolved[model] = hits
        on_subset = len(hits - excluded)
        runs[model] = dict(attempts=attempts, resolved=len(hits), percent=100*len(hits)/len(by_id),
                           public_long_task_hits=len(hits & long_tasks),
                           no_generation=len(raw["no_generation"]), no_logs=len(raw["no_logs"]),
                           excluded_resolved=sorted(hits & excluded), subset_resolved=on_subset,
                           subset_percent=100*on_subset/(len(by_id)-len(excluded)))
    comparisons = {}
    for a, b in [("sonnet35", "sonnet37"), ("sonnet37", "sonnet4"), ("opus4", "sonnet4")]:
        left, right = resolved[a], resolved[b]
        groups = dict(both=left & right, left_only=left - right, right_only=right - left,
                      neither=by_id.keys() - (left | right))
        assert sum(len(g) for g in groups.values()) == 500
        comparisons[a + "_vs_" + b] = {
            k: dict(count=len(g), by_repo=dict(sorted(Counter(by_id[i] for i in g).items())),
                    ids_sha256=sha256("\n".join(sorted(g)).encode()).hexdigest())
            for k, g in groups.items()
        }
    candidates = {}
    for name, (single, high) in manifest["release_table"].items():
        n = 489 if name == "sonnet37" else 500
        candidates[name] = dict(single_500=possible_counts(single, 500), high_n=n, high=possible_counts(high, n))
    candidates["sonnet37"]["single_489"] = possible_counts(63.7, 489)
    return dict(manifest_sha256=sha256(SOURCES.read_bytes()).hexdigest(), submission_revision=manifest["revision"],
                rows=len(by_id), repositories=len(set(by_id.values())), exclusions=len(excluded),
                durations=dict(sorted(durations.items())), public_long_tasks=len(long_tasks),
                excluded_by_duration=dict(Counter(r["difficulty"] for r in columns if r["instance_id"] in excluded)),
                excluded_by_repo=dict(sorted(Counter(by_id[i] for i in excluded).items())),
                runs=runs, paired=comparisons, compatible_single_counts=candidates,
                scope="Archived issue sets. The same 489-ID filter is applied for comparison only. No model or tests executed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing issue and submission files")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--check-text", action="store_true", help="Also check the author's local web extracts")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()
    result = measure(args.cache, args.fetch, args.check_text)
    args.output.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["runs"], result["compatible_single_counts"])
    for name, groups in result["paired"].items():
        print(name, {k: v["count"] for k, v in groups.items()})
