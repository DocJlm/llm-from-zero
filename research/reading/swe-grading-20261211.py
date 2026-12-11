"""Feed constructed status lines into two pinned parsers and the grading functions.
No candidate code, patch, test suite, image or shell command is run.
"""
import argparse
import ast
from dataclasses import dataclass
from enum import Enum
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Any
from urllib.request import urlopen

import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[2]
FILES = ROOT / "research/manifests/swe-grading-20261211.json"
TASKS = ROOT / "research/manifests/claude-swe-20261211.json"
CACHED = ROOT / ".references/swe-grading-20261211"
SYMPY, PYLINT = "sympy__sympy-18199", "pylint-dev__pylint-4551"


def inputs(cache, fetch):
    manifest = json.loads(FILES.read_bytes())
    sources = {}
    for item in manifest["files"]:
        name = item["path"]
        dest = cache / name
        if fetch and not dest.is_file():
            url = f"https://raw.githubusercontent.com/{manifest['project']}/{manifest['commit']}/{name}"
            with urlopen(url, timeout=35) as r:
                raw = r.read(item["size"] + 1)
        else:
            raw = dest.read_bytes()
        assert len(raw) == item["size"] and sha256(raw).hexdigest() == item["sha256"]
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == item["blob"]
        if not dest.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        sources[name] = raw.decode()
    assert sources["LICENSE"].startswith("MIT License")
    return sources


def selected_functions(files):
    # Only the named definitions from the pinned snapshots. No package imports or evaluation driver.
    context = dict(re=re, Enum=Enum, dataclass=dataclass, Any=Any, __name__=__name__)
    harness = "swebench/harness/"
    def include(path, names):
        nodes = [n for n in ast.parse(files[path]).body
                 if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
        assert {n.name for n in nodes} == set(names)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), path, "exec"), context)
    include("swebench/types.py", ["TestSpec"])
    constants = files[harness+"constants/__init__.py"]
    include(harness+"constants/__init__.py", ["TestStatus", "EvalType", "ResolvedStatus"])
    for n in ast.parse(constants).body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            context[n.targets[0].id] = n.value.value
    parsers = harness+"log_parsers/python.py"
    include(parsers, ["parse_log_sympy", "parse_log_pytest_options"])
    assert "parse_log_pylint = parse_log_pytest_options" in files[parsers]
    assert '"pylint-dev/pylint": parse_log_pylint' in files[parsers]
    assert '"sympy/sympy": parse_log_sympy' in files[parsers]
    context["PARSER_REGISTRY"] = {"sympy/sympy": context["parse_log_sympy"],
                                  "pylint-dev/pylint": context["parse_log_pytest_options"]}
    include(harness+"grading.py", ["test_passed", "test_failed", "get_logs_eval", "get_eval_tests_report",
                                    "compute_fail_to_pass", "compute_pass_to_pass", "get_resolution_status",
                                    "get_eval_report"])
    return context


def inspect(context, dataset):
    expected = json.loads(TASKS.read_bytes())["benchmark"]["sha256"]
    assert sha256(dataset.read_bytes()).hexdigest() == expected
    rows = pq.read_table(dataset, filters=[("instance_id", "in", [SYMPY, PYLINT])],
                         columns=["instance_id", "repo", "version", "FAIL_TO_PASS", "PASS_TO_PASS"]).to_pylist()
    assert len(rows) == 2
    cases = {}
    for row in sorted(rows, key=lambda r: r["instance_id"]):
        issue = row["instance_id"]
        f2p, p2p = [json.loads(row[name]) for name in ("FAIL_TO_PASS", "PASS_TO_PASS")]
        assert len(set(f2p+p2p)) == len(f2p+p2p)
        # Fix the two settings explicitly, without assuming which historical deployment was used.
        spec = context["TestSpec"](instance_id=issue, repo=row["repo"], version=row["version"],
                                   image="", eval_script_list=[], FAIL_TO_PASS=f2p, PASS_TO_PASS=p2p,
                                   log_parser=row["repo"], eval_type="pass_and_fail")
        results = {}
        def evaluate(name, lines, counts, full, *, timeout=False):
            content = "\n".join([context["START_TEST_OUTPUT"], *lines, context["END_TEST_OUTPUT"]])
            if timeout:
                content += "\n" + context["TESTS_TIMEOUT"]
            with TemporaryDirectory() as d:
                p = Path(d) / "constructed.txt"
                p.write_text(content, encoding="utf8")
                parsed, found = context["get_logs_eval"](spec, str(p))
                report = context["get_eval_report"](spec, {"instance_id": issue, "model_patch": "placeholder"},
                                                    str(p), True)[issue]
            assert report["resolved"] is full and found == (not timeout)
            item = dict(input_sha256=sha256(content.encode()).hexdigest(), parsed=len(parsed),
                        found=found, resolved=report["resolved"])
            if found:
                detail = report["tests_status"]
                actual = [[len(detail[k][f]) for f in ("success", "failure")] for k in ("FAIL_TO_PASS", "PASS_TO_PASS")]
                assert actual == counts, (name, actual)
                item.update(f2p=actual[0], p2p=actual[1], ratio=[context["compute_fail_to_pass"](detail),
                            context["compute_pass_to_pass"](detail)], status=context["get_resolution_status"](detail))
            else:
                assert "tests_status" not in report
            results[name] = item

        if issue == SYMPY:
            assert f2p == ["test_solve_modular"] and len(p2p) == 113 and "test_residue" not in f2p+p2p
            old = [k+" ok" for k in p2p]
            ok = f2p[0]+" ok"
            fail = f2p[0]+" F"
            yes, no = [[1, 0], [113, 0]], [[0, 1], [113, 0]]
            evaluate("all_listed", old+[ok], yes, True)
            evaluate("additional_failure", old+[ok, "test_residue F"], yes, True)
            evaluate("missing_repair", old+["test_residue ok"], no, False)
            evaluate("one_regression_missing", old[1:]+[ok], [[1, 0], [112, 1]], False)
            evaluate("fail_then_pass", old+[fail, ok], yes, True)
            evaluate("pass_then_fail", old+[ok, fail], no, False)
            evaluate("timeout_marker", old+[ok], None, False, timeout=True)
        else:
            assert issue == PYLINT and len(f2p) == 10 and not p2p
            rest = ["PASSED "+key for key in f2p[1:]]
            for state, ok, bad in [("PASSED", 10, 0), ("FAILED", 9, 1), ("ERROR", 9, 1), ("XFAIL", 10, 0),
                                    ("SKIPPED", 9, 0), ("MISSING", 9, 1)]:
                substitute = [] if state == "MISSING" else [state+" "+f2p[0]]
                evaluate(state, rest+substitute, [[ok, bad], [0, 0]], bad == 0)
            evaluate("all_skipped", ["SKIPPED "+key for key in f2p], [[0, 0], [0, 0]], True)
        cases[issue] = results
    return dict(manifest_sha256=sha256(FILES.read_bytes()).hexdigest(), parquet_sha256=expected,
                evidence="Constructed status lines for real test lists, selected pinned Python parsers, pass_and_fail. "
                         "No historic logs, test execution, models, containers or candidate patches.", cases=cases)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--cache", type=Path, default=CACHED)
    parser.add_argument("--dataset", type=Path, default=ROOT/".references/devstral-20261108/verified-test.parquet")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()
    result = inspect(selected_functions(inputs(args.cache, args.fetch)), args.dataset)
    args.output.write_bytes((json.dumps(result, indent=2)+"\n").encode())
    for key, group in result["cases"].items():
        print(key, {name: r["resolved"] for name, r in group.items()})
