"""Five fixed CPU paths, or standard-library read-only result verification."""
if not __debug__:
    raise RuntimeError("Lab74 requires ordinary Python mode, not -O/-OO")

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import traceback

from protocol import (PATHS, ZERO_FIELDS, digest, load_config, require,
                      source_identities, verify_saved, write_json)


def run(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "lab74-report-v1", "complete": False, "stage": "preflight",
              "started_utc": datetime.now(timezone.utc).isoformat(),
              "environment": {"python": sys.version, "executable": sys.executable,
                              "platform": platform.platform(), "cwd": str(Path.cwd())},
              "sources": {}, "checks": [], "comparisons": [], "paths": [],
              "costs": {"autograd": {"attempted": 0, "completed": 0},
                        "candidate_scalar_math": {name: {"attempted": 0, "completed": 0}
                                                  for name in ("sqrt", "erf", "exp")},
                        "zero_work": dict.fromkeys(ZERO_FIELDS, 0)},
              "scope": "Two fixed fixtures, five complete paths; logical ownership, no distributed backend."}
    for name, kind in PATHS:
        report["paths"].append({"id": name, "kind": kind, "complete": False,
            "status": "pending", "phase_status": {"forward": "pending", "backward": "pending"},
            "calls": {phase: {"attempted": 0, "completed": 0} for phase in ("forward", "backward")},
            "forward": {}, "backward": {}})
    paths = {path["id"]: path for path in report["paths"]}
    active_check = None
    active_phase = None

    def persist():
        write_json(output / "progress.json", report)

    def phase(path_id, name, function):
        nonlocal active_phase
        path = paths[path_id]
        active_phase = (path, name)
        report["stage"] = path_id + "/" + name
        path["status"] = "running"
        path["phase_status"][name] = "running"
        persist()
        path["calls"][name]["attempted"] += 1
        value = function(path[name])
        path["calls"][name]["completed"] += 1
        path["phase_status"][name] = "complete"
        if name == "backward":
            path["complete"], path["status"] = True, "complete"
        persist()
        active_phase = None
        return value

    def checked(number, function):
        nonlocal active_check
        active_check = report["checks"][number - 1]
        active_check["status"] = "running"
        report["stage"] = "check_" + str(number)
        persist()
        function(active_check)
        active_check["status"] = "passed"
        persist()
        active_check = None

    try:
        persist()
        # Numerical modules are deliberately absent from the verify route.
        import checks
        import context_attention
        import mlp
        import references
        report["checks"] = [{"id": i, "name": name, "status": "pending", "details": []}
                            for i, name in enumerate(checks.NAMES, 1)]
        report["sources"] = source_identities()
        fixture, input_bytes = load_config()
        report["fixture"] = fixture
        with (output / "input.json").open("xb") as stream:
            stream.write(input_bytes)
        report["input_identity"] = digest(input_bytes)
        checked(1, lambda c: checks.inputs(fixture, c))
        report["stage"] = "load_reference_runtime"
        persist()
        torch = references.load_torch()
        report["environment"].update({"torch": str(torch.__version__), "torch_threads": torch.get_num_threads(),
                                       "device": "cpu", "dtype": "torch.float64"})
        f = fixture["mlp"]
        context = phase("mlp_dense", "forward", lambda sink: references.mlp_forward(torch, f, sink))
        phase("mlp_dense", "backward", lambda sink: references.mlp_backward(torch, context, sink, report["costs"]))
        del context
        for path_id, mode in (("mlp_tp", "tp"), ("mlp_tp_sp", "tp_sp")):
            phase(path_id, "forward", lambda sink: mlp.forward(f, mode, sink, report["costs"]))
            phase(path_id, "backward", lambda sink: mlp.backward(f, paths[path_id]["forward"], sink, report["costs"]))
        checked(2, lambda c: checks.mlp_equivalence(fixture, paths, report["comparisons"], c))
        checked(3, lambda c: checks.mlp_ownership(fixture, paths, c))

        a = fixture["context_attention"]
        context = phase("attention_dense", "forward", lambda sink: references.attention_forward(torch, a, sink))
        phase("attention_dense", "backward", lambda sink: references.attention_backward(torch, context, sink, report["costs"]))
        del context
        phase("attention_cp", "forward", lambda sink: context_attention.forward(a, sink, report["costs"]))
        phase("attention_cp", "backward", lambda sink: context_attention.backward(a, paths["attention_cp"]["forward"], sink, report["costs"]))
        checked(4, lambda c: checks.attention_equivalence(fixture, paths, report["comparisons"], c))
        checked(5, lambda c: checks.context_ownership(fixture, paths, c))
        checked(6, lambda c: checks.budget(paths, report["costs"], c))

        def identity_checks(check):
            checks.demand(check, "fixed source bytes unchanged", source_identities() == report["sources"])
            checks.demand(check, "original input bytes preserved", digest((output / "input.json").read_bytes()) == report["input_identity"])
            checks.demand(check, "207 stored value comparisons", len(report["comparisons"]) == 207 and
                          all(row["passed"] for row in report["comparisons"]))
        checked(7, identity_checks)
        report["complete"], report["stage"] = True, "complete"
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        artifacts = {"input.json": report["input_identity"]}
        for name in ("progress.json", "report.json"):
            intended = write_json(output / name, report, exclusive=(name == "report.json"))
            actual = digest((output / name).read_bytes())
            require(actual == intended, "Result write mismatch: " + name)
            artifacts[name] = actual
        write_json(output / "manifest.json", {"schema": "lab74-manifest-v1", "complete": True,
                   "sources": report["sources"], "artifacts": artifacts}, exclusive=True)
        return {"complete": True, "output": str(output), "forward": 5, "backward": 5,
                "autograd": report["costs"]["autograd"], "checks": 7,
                "value_comparisons": len(report["comparisons"])}, 0
    except BaseException as error:
        if report["stage"] == "complete":
            report["stage"] = "save_result_package"
            report["checks"][6]["status"] = "failed"
            report["checks"][6]["details"].append({"label": "result package committed", "passed": False})
        report["complete"] = False
        if active_check is not None:
            active_check["status"] = "failed"
        if active_phase is not None:
            path, name = active_phase
            path["status"] = "failed"
            path["phase_status"][name] = "failed"
        report["failure"] = {"type": type(error).__name__, "message": str(error),
                             "stage": report["stage"], "traceback": traceback.format_exc()}
        for name, value in (("failure.json", report["failure"]), ("progress.json", report)):
            try:
                write_json(output / name, value)
            except BaseException as save_error:
                print("Could not preserve " + name + ": " + repr(save_error), file=sys.stderr)
        return {"complete": False, "output": str(output), "failure": report["failure"],
                "path_calls": {p["id"]: p["calls"] for p in report["paths"]}, "costs": report["costs"]}, 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--output", required=True)
    verify_parser = sub.add_parser("verify")
    verify_parser.add_argument("--result", required=True)
    args = parser.parse_args()
    if args.command == "run":
        result, code = run(args.output)
    else:
        result, code = verify_saved(args.result), 0
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
