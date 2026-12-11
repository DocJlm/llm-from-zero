"""Compare issue text, added checks and grading lists without executing a patch."""
from ast import literal_eval
from hashlib import sha256
import json
from pathlib import Path
import re

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = ROOT / ".references/devstral-20261108/verified-test.parquet"
MANIFEST = ROOT / "research/manifests/claude-swe-20261211.json"
PYLINT = "pylint-dev__pylint-4551"
SYMPY = "sympy__sympy-18199"


def roots(a, n, modulus):
    return [x for x in range(modulus) if pow(x, n, modulus) == a % modulus]


def residue_tests(row):
    calls = re.findall(r"^\+ +assert nthroot_mod\(([^)]+)\) == (\[[\d, ]*\])$",
                       row["test_patch"], re.M)
    assert len(calls) == 7
    checks = []
    for args, target in calls:
        a, n, modulus = literal_eval(args)[:3]
        computed = roots(a, n, modulus)
        assert computed == literal_eval(target)
        checks.append(dict(a=a, exponent=n, modulus=modulus, zero_remainder=a % modulus == 0,
                           computed=computed))
    answers = [roots(17*17, 5, 17), roots(1, 3, 8), roots(4, 4, 9)]
    assert answers == [[0], [1], [4, 5]]
    assert json.loads(row["FAIL_TO_PASS"]) == ["test_solve_modular"]
    assert "test_residue" not in json.loads(row["PASS_TO_PASS"])
    return dict(added=checks, statement=answers[0], solveset_mod8=answers[1], solveset_mod9=answers[2])


def inspect(benchmark=BENCHMARK, submissions=ROOT / ".references/claude-swe-20261211"):
    manifest = json.loads(MANIFEST.read_bytes())
    assert sha256(benchmark.read_bytes()).hexdigest() == manifest["benchmark"]["sha256"]
    rows = pq.read_table(benchmark, filters=[("instance_id", "in", [PYLINT, SYMPY])],
                         columns=["instance_id", "test_patch", "problem_statement", "FAIL_TO_PASS", "PASS_TO_PASS"])
    by_id = {r["instance_id"]: r for r in rows.to_pylist()}
    assert len(rows) == len(by_id) == 2
    reports = {}
    for issue, row in by_id.items():
        reports[issue] = dict(sha256={k: sha256(v.encode()).hexdigest() for k, v in row.items() if k != "instance_id"},
                              repair_ids=len(json.loads(row["FAIL_TO_PASS"])),
                              regression_ids=len(json.loads(row["PASS_TO_PASS"])))
    row = by_id[PYLINT]
    assert "get_annotation" not in row["problem_statement"]
    assert "+from pylint.pyreverse.utils import get_annotation," in row["test_patch"]
    reports[PYLINT].update(required_name="get_annotation", named_in_statement=False, added_import=True)
    reports[SYMPY].update(residue_tests(by_id[SYMPY]))
    checked = 0
    for entry in manifest["artifacts"]:
        if entry["path"].endswith("/results/results.json"):
            raw = (submissions / entry["path"]).read_bytes()
            assert sha256(raw).hexdigest() == entry["sha256"]
            assert set(by_id).isdisjoint(json.loads(raw)["resolved"])
            checked += 1
    assert checked == 4
    return dict(dataset_sha256=manifest["benchmark"]["sha256"], issues=reports,
                neither_id_in_resolved=checked,
                scope="Field inspection and independent modular arithmetic only. No test runner or candidate patch replay.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    result = inspect()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print([check["computed"] for check in result["issues"][SYMPY]["added"]])
