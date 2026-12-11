"""Compare archived and constructed test statuses. The default reads our summaries offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[2]
READ = ROOT / "research/reading"
MANIFEST = ROOT / "research/manifests"
CACHE = ROOT / ".references"
PYLINT = "pylint-dev__pylint-4551"
SYMPY = "sympy__sympy-18199"
IMAGE = "matplotlib__matplotlib-20488"
STATES = ("archive", "MISSING", "SKIPPED", "all_skipped", "FAILED", "ERROR", "XFAIL", "PASSED")
MODELS = ("sonnet35", "sonnet37", "opus4", "sonnet4")


def source(name):
    return MANIFEST / (name + "-20261211.json")


def recorded(name):
    return json.loads((READ / (name + "-20261211.json")).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def simple_count(statuses):
    # Count only names on the repair list, with the selected pass_and_fail rules.
    counts = Counter(statuses)
    success = counts["PASSED"] + counts["XFAIL"]
    failure = counts["MISSING"] + counts["ERROR"] + counts["FAILED"]
    assert success + failure + counts["SKIPPED"] == len(statuses) == 10
    return [success, failure]


def view():
    grading, output, omitted = [recorded("swe-"+name) for name in ("grading", "output", "omissions")]
    assert output["manifest_sha256"] == digest(source("swe-output"))
    assert grading["manifest_sha256"] == output["scorer_manifest_sha256"] == digest(source("swe-grading"))
    assert omitted["inputs"] == output["task_sources_sha256"] == digest(source("claude-swe"))
    assert omitted["manifest"] == digest(source("swe-omissions"))
    historical = {}
    for name in MODELS:
        pair = {r["issue"]:r for r in output["results"] if r["submission"] == name}
        assert set(pair) == {PYLINT, SYMPY} and all(r["report_labels_match"] for r in pair.values())
        assert all(not r["resolved"] and r["marker_pair"] == (name in MODELS[2:]) for r in pair.values())
        p, s = pair[PYLINT], pair[SYMPY]
        assert p["repair_missing"] == p["repair_list_failed"] == 10 and p["repair_failed"] == 0
        assert s["repair_failed"] == s["repair_list_failed"] == 1 and s["retained_passes"] == 113
        image = omitted["submissions"][name]["reports"][IMAGE]
        assert image["FAIL_TO_PASS"] == [1, 0] and image["PASS_TO_PASS"] == [110, 1]
        historical[name] = dict(import_error=p["lines"]["missing_import"],
                                composite_case=s["lines"]["composite_case"],
                                scored_failure=s["lines"]["scored_failure"], http_403=image["log_lines"][2])
    assert len(output["results"]) == 8
    assert sum(len(group) for group in grading["cases"].values()) == 14
    assert Counter(row["label"] for run in omitted["submissions"].values()
                   for row in run["reports"].values()) == omitted["labels"]
    assert sum(omitted["labels"].values()) == 44
    cases = []
    for state in STATES:
        if state == "archive":
            statuses = ["MISSING"] * 10
            expected = dict(f2p=[0, 10], ratio=[0, 1], resolved=False)
        else:
            statuses = ["SKIPPED"]*10 if state == "all_skipped" else [state] + ["PASSED"]*9
            expected = grading["cases"][PYLINT][state]
        ok, fail = simple_count(statuses)
        total = ok+fail
        # The selected reference scorer returns 1 for an empty group.
        ratio = ok/total if total else 1
        assert expected["f2p"] == [ok, fail] and expected["ratio"] == [ratio, 1]
        assert expected["resolved"] == (ratio == 1)
        cases.append(dict(state=state, source="historical" if state == "archive" else "constructed",
                          logged=10-statuses.count("MISSING"), passed=ok, failed=fail,
                          omitted=10-total, denominator=total, resolved=expected["resolved"]))
    return dict(cases=cases, line_numbers=historical, eleven_by_four=omitted["labels"])


def verify_inputs(fetch):
    # These four project scripts read public data. Downloaded grading definitions run only in replay().
    scripts = {name:run_path(str(READ / (name+"-20261211.py")))
               for name in ("claude-swe", "swe-grading", "swe-output", "swe-omissions")}
    archive = scripts["claude-swe"]
    meta = json.loads(source("claude-swe").read_bytes())
    directory = archive["CACHE"]
    data = directory / "verified-test.parquet"
    archive["obtain"](data, meta["benchmark"], fetch)
    for entry in meta["artifacts"]:
        archive["obtain"](directory/entry["path"], entry, fetch)
    grader = scripts["swe-grading"]
    src = grader["inputs"](grader["CACHED"], fetch)
    history = scripts["swe-output"]["historical_files"](CACHE/"swe-output-20261211", fetch)
    extras = scripts["swe-omissions"]["obtain"](CACHE/"swe-omissions-20261211", fetch)
    assert (len(meta["artifacts"])+1, len(src), len(history), sum(v is not None for v in extras.values())) == (12, 5, 16, 46)
    return scripts, src, data, directory


def replay(scripts, src, data, directory):
    grader = scripts["swe-grading"]
    observed = grader["inspect"](grader["selected_functions"](src), data)
    assert observed == recorded("swe-grading"), "constructed cases differ"
    for name in ["swe-output", "swe-omissions"]:
        actual = scripts[name]["check"](CACHE/(name+"-20261211"), False, data, directory)
        assert actual == recorded(name), f"{name} differs"
    print("Matched 14 constructed cases, 8 report/output pairs and 44 issue/submission combinations.")


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=STATES, help="Show one Pylint row")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fetch", action="store_true", help="Fetch and verify missing files. Requires pyarrow.")
    group.add_argument("--replay", action="store_true", help="Check local files and run selected grading functions offline")
    args = parser.parse_args()
    facts = view()
    if args.fetch or args.replay:
        scripts, src, data, directory = verify_inputs(args.fetch)
        print("Verified 79 fixed files. Two historical 404s are recorded separately.")
        if args.replay:
            replay(scripts, src, data, directory)
    if args.case:
        facts, = [row for row in facts["cases"] if row["state"] == args.case]
    print(json.dumps(facts, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
