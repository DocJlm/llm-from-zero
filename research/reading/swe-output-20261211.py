"""Read eight public outputs, the submitters' reports, and the two fixed grading lists.
The historical logs are inert text. No patch, project test, model, or recorded command runs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
from runpy import run_path
from urllib.request import urlopen

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "research/manifests/swe-output-20261211.json"
GRADING = Path(__file__).with_name("swe-grading-20261211.py")
SUBMISSIONS = Path(__file__).with_name("claude-swe-20261211.py")
CACHE = ROOT / ".references/swe-output-20261211"
BASE = "https://swe-bench-submissions.s3.amazonaws.com/"
F2P, P2P = "FAIL_TO_PASS", "PASS_TO_PASS"


def historical_files(cache, fetch):
    manifest = json.loads(SOURCES.read_bytes())
    records = manifest["files"]
    assert len({r["path"] for r in records}) == len(records) == 16
    assert sum(r["bytes"] for r in records) == manifest["total_bytes"] == 197982

    def obtain(r):
        k = r["path"]
        assert k.startswith("verified/") and ".." not in k and r["url"] == BASE+k
        dest = cache/k
        if fetch and not dest.exists():
            with urlopen(r["url"], timeout=30) as response:
                assert response.status == 200
                raw = response.read(r["bytes"]+1)
        else:
            raw = dest.read_bytes()
        assert len(raw) == r["bytes"] and sha256(raw).hexdigest() == r["sha256"], k
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        return k, dest

    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(obtain, records))


def locate(lines, token):
    found, = [i for i, line in enumerate(lines, 1) if token in line]
    return found


def facts(lines, sympy):
    if not sympy:
        return dict(command=locate(lines, "+ pytest -rA tests/unittest_pyreverse_writer.py"),
                    collecting=locate(lines, "ERROR collecting tests/unittest_pyreverse_writer.py"),
                    missing_import=locate(lines, "ImportError: cannot import name 'get_annotation'"),
                    interrupted=locate(lines, "1 error during collection"))
    return dict(command=locate(lines, "+ bin/test -C --verbose sympy/ntheory/tests/test_residue.py "
                                      "sympy/solvers/tests/test_solveset.py"),
                composite_case=locate(lines, "assert nthroot_mod(29, 31, 74) == [45]"),
                exception=locate(lines, "NotImplementedError: Not implemented for composite p"),
                extra_trig=locate(lines, "test_solveset.py:test_solve_trig "),
                extra_hyperbolic=locate(lines, "test_solveset.py:test_solve_hyperbolic "),
                scored_failure=locate(lines, "assert solveset(Mod(x**3, 8) - 1, x, S.Integers) =="),
                totals=locate(lines, "tests finished: 113 passed, 3 failed, 3 skipped, 12 expected to fail,"),
                exceptions=locate(lines, "1 exceptions, in "))


def check(cache, fetch, dataset, submission_cache):
    grading = run_path(str(GRADING))
    archive = run_path(str(SUBMISSIONS))
    code = grading["selected_functions"](grading["inputs"](grading["CACHED"], False))
    tasks = json.loads(archive["SOURCES"].read_bytes())
    attrs = {r["path"]: r for r in tasks["artifacts"]}
    assert sha256(dataset.read_bytes()).hexdigest() == tasks["benchmark"]["sha256"]
    ids = [grading["PYLINT"], grading["SYMPY"]]
    rows = pq.read_table(dataset, filters=[("instance_id", "in", ids)],
                         columns=["instance_id", "repo", "version", F2P, P2P]).to_pylist()
    by_id = {r["instance_id"]: r for r in rows}
    assert len(rows) == len(by_id) == 2
    inputs = historical_files(cache, fetch)
    results = []
    for (name, run), issue in product(archive["RUNS"].items(), ids):
        prefix = f"evaluation/verified/{run}/"
        meta_path = prefix+"metadata.yaml"
        meta = archive["obtain"](submission_cache/meta_path, attrs[meta_path], False).decode()
        key = re.search(r"logs: s3://swe-bench-submissions/(\S+)", meta)[1]
        assert key == f"verified/{run}/logs"
        outcome_path = prefix+"results/results.json"
        outcome = json.loads(archive["obtain"](submission_cache/outcome_path, attrs[outcome_path], False))
        report = json.loads(inputs.pop(f"{key}/{issue}/report.json").read_bytes())
        envelope = issue in report
        if envelope:
            assert list(report) == [issue]
            report = report[issue]
        assert report["patch_exists"] and report["patch_successfully_applied"] and not report["patch_is_None"]
        assert report["resolved"] == (issue in outcome["resolved"]) == False
        path = inputs.pop(f"{key}/{issue}/test_output.txt")
        content = path.read_bytes().decode()
        lines = content.splitlines()
        sympy = issue == ids[1]
        evidence = facts(lines, sympy)
        row = by_id[issue]
        repair, keep = json.loads(row[F2P]), json.loads(row[P2P])
        spec = code["TestSpec"](instance_id=issue, image="", eval_script_list=[], version=row["version"],
                                repo=row["repo"], FAIL_TO_PASS=repair, PASS_TO_PASS=keep,
                                log_parser=row["repo"], eval_type="pass_and_fail")
        markers = [content.count(code[x]) for x in ("START_TEST_OUTPUT", "END_TEST_OUTPUT")]
        mapped, accepted = code["get_logs_eval"](spec, str(path))
        assert markers == ([1, 1] if accepted else [0, 0])
        if not accepted:
            # Old logs lack the two delimiters. Do not claim a replay of their original driver.
            mapped = code["PARSER_REGISTRY"][spec.log_parser](content, spec)
        paired = code["get_eval_tests_report"](mapped, {F2P: repair, P2P: keep})
        recorded = report["tests_status"]
        assert set(paired) == set(recorded)
        for group in paired:
            assert set(paired[group]) == set(recorded[group]) == {"success", "failure"}
            for status, names in paired[group].items():
                assert sorted(names) == sorted(recorded[group][status]), (name, issue, group, status)
        assert not paired[F2P]["success"] and sorted(paired[F2P]["failure"]) == sorted(repair)
        assert not paired[P2P]["failure"] and sorted(paired[P2P]["success"]) == sorted(keep)
        assert code["get_resolution_status"](paired) == "RESOLVED_NO"
        if sympy:
            assert mapped["test_solve_modular"] == "FAILED" and len(keep) == 113
            assert not {"test_residue", "test_solve_trig", "test_solve_hyperbolic"}.intersection(repair+keep)
        else:
            assert len(repair) == 10 and not keep and set(repair).isdisjoint(mapped)
        results.append(dict(submission=name, issue=issue, report_nested=envelope, output_lines=len(lines),
                            lines=evidence, marker_pair=accepted, parsed_keys=len(mapped),
                            repair_missing=sum(t not in mapped for t in repair),
                            repair_failed=sum(mapped.get(t) == "FAILED" for t in repair),
                            repair_list_failed=len(paired[F2P]["failure"]), retained_passes=len(keep),
                            report_labels_match=True, resolved=report["resolved"]))
    assert not inputs and sum(r["marker_pair"] for r in results) == 4
    return dict(manifest_sha256=sha256(SOURCES.read_bytes()).hexdigest(),
                task_sources_sha256=sha256(archive["SOURCES"].read_bytes()).hexdigest(),
                scorer_manifest_sha256=sha256(grading["FILES"].read_bytes()).hexdigest(),
                scope="Eight historic report/log pairs. Fixed later parser, explicit pass_and_fail. "
                      "Undelimited outputs parsed separately. No inference or test execution.", results=results)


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
    for r in result["results"]:
        print(r["submission"], r["issue"], r["marker_pair"], r["lines"])
