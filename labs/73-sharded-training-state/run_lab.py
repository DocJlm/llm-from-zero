"""Lab73: one fixed standard-library simulation, or read-only saved verification."""
if not __debug__:
    raise RuntimeError("Lab73 requires ordinary Python mode; do not use -O or -OO")

import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import traceback

from protocol import (EXPECTED_COSTS, decode, digest, encode, load_config, require,
                      source_identities, verify_saved, write_json)


def run(output):
    output = Path(output).resolve()
    # Before importing numerical modules or creating any candidate/reference state.
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": "lab73-report-v1", "complete": False, "stage": "preflight",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": sys.version, "executable": sys.executable,
                        "platform": platform.platform(), "cwd": str(Path.cwd())},
        "sources": {}, "checks": [], "costs": {
            name: {"attempted": 0, "completed": 0} for name in EXPECTED_COSTS},
        "zero_work": dict.fromkeys(("model_forward", "model_backward", "torch",
                                    "real_communication", "workers", "timing"), 0),
        "reference": {}, "candidate": {}, "operations": [], "payload": {},
        "comparisons": [], "checkpoint": {}, "stages": [],
        "scope": "Prescribed gradients, logical payload simulation; no model, network or memory measurement.",
    }
    active_check = None

    def persist():
        write_json(output / "progress.json", report)

    def stage(name, function):
        report["stage"] = name
        entry = {"name": name, "complete": False}
        report["stages"].append(entry)
        persist()
        value = function()
        entry["complete"] = True
        persist()
        return value

    def checked(number, function):
        nonlocal active_check
        active_check = report["checks"][number - 1]
        active_check["status"] = "running"
        value = stage("check_" + str(number), lambda: function(active_check))
        active_check["status"] = "passed"
        persist()
        active_check = None
        return value

    try:
        persist()
        # verify subcommand does not reach these imports.
        import checks
        import mechanisms
        import reference
        report["checks"] = [{"id": i, "name": name, "status": "pending", "details": []}
                            for i, name in enumerate(checks.CHECK_NAMES, 1)]
        report["sources"] = source_identities()
        fixture = load_config()
        report["fixture"] = fixture
        checked(1, lambda c: checks.input_contract(fixture, c))
        state = stage("construct_two_owners", lambda: mechanisms.make_shards(fixture, report["candidate"]))
        report["initial_shards"] = copy.deepcopy(state)
        checked(2, lambda c: checks.partition(state, c))
        stage("independent_full_reference", lambda: reference.full_reference(
            fixture, report["reference"], report["costs"]))

        def initialize_payload():
            ledger = mechanisms.PayloadLedger(report["payload"])
            for rank, owner in enumerate(state["ranks"]):
                ledger.allocate(rank, "sharded_parameters", sum(len(p["p"]) for p in owner["parameters"].values()))
                for name in ("m", "v"):
                    ledger.allocate(rank, "optimizer_" + name, sum(len(p[name]) for p in owner["parameters"].values()))
            ledger.snapshot("sharded_initial")
            return ledger
        ledger = stage("initialize_payload_ledger", initialize_payload)
        operations, costs = report["operations"], report["costs"]
        root = stage("root_forward_ag", lambda: mechanisms.gather(state, "root", "forward", operations, ledger, costs))
        child = stage("child_forward_ag", lambda: mechanisms.gather(state, "child", "forward", operations, ledger, costs))
        stage("release_child_forward", lambda: mechanisms.release_gather(child, ledger, "child_forward_released"))
        child = stage("child_backward_ag", lambda: mechanisms.gather(state, "child", "backward", operations, ledger, costs))
        stage("read_prescribed_gradient_contributions", lambda: mechanisms.prescribed_gradients(fixture, state))
        stage("release_child_backward", lambda: mechanisms.release_gather(child, ledger, "child_backward_released"))
        stage("child_mean_rs", lambda: mechanisms.mean_reduce_scatter(state, "child", operations, ledger, costs))
        stage("release_root_backward", lambda: mechanisms.release_gather(root, ledger, "root_backward_released"))
        stage("root_mean_rs", lambda: mechanisms.mean_reduce_scatter(state, "root", operations, ledger, costs))
        checked(3, lambda c: checks.collectives(fixture, operations, report["reference"], c))
        stage("one_owner_update", lambda: mechanisms.owner_update(fixture, state, costs))
        checked(4, lambda c: checks.compare_states(fixture, state, report["reference"], report["comparisons"], c))
        stage("release_gradients", lambda: mechanisms.release_gradients(state, ledger))
        checked(5, lambda c: checks.payload(report["payload"], c))

        def roundtrip(check):
            sink = report["checkpoint"]
            sink["complete"] = False
            sink["saved_state"] = mechanisms.export_checkpoint(fixture, state, report["sources"])
            saved = sink["saved_state"]
            count = sum(len(parameter[key]) for owner in saved["ranks"]
                        for parameter in owner["parameters"].values() for key in ("p", "m", "v"))
            checks.demand(check, "39 saved state values", count == 39, count)
            checks.demand(check, "gradient-free update boundary", state["step"] == 3 and
                          all(not owner["gradient_buffers"] for owner in state["ranks"]))
            data = encode(saved)
            sink["written_identity"] = digest(data)
            costs["checkpoint_write"]["attempted"] += 1
            with (output / "checkpoint.json").open("xb") as stream:
                stream.write(data)
            costs["checkpoint_write"]["completed"] += 1
            # Exactly one read for the numerical state roundtrip. Hash these same bytes.
            costs["checkpoint_read"]["attempted"] += 1
            loaded_bytes = (output / "checkpoint.json").read_bytes()
            costs["checkpoint_read"]["completed"] += 1
            sink["read_identity"] = digest(loaded_bytes)
            sink["loaded_state"] = decode(loaded_bytes)
            checks.demand(check, "checkpoint byte identity", sink["read_identity"] == sink["written_identity"])
            checks.demand(check, "complete loaded layout and state", sink["loaded_state"] == saved)
            sink["restored"] = {}
            restored = mechanisms.make_shards(fixture, sink["restored"], checkpoint=sink["loaded_state"])
            sink["restored_alias_is"] = checks.partition(restored, check, "restored")
            sink["reexported_state"] = mechanisms.export_checkpoint(fixture, restored, report["sources"])
            sink["roundtrip_equal"] = sink["reexported_state"] == saved
            checks.demand(check, "same-layout state and metadata roundtrip", sink["roundtrip_equal"])
            sink["complete"] = True

        checked(7, roundtrip)
        checked(6, lambda c: checks.budget(costs, c))

        def identities(check):
            checks.demand(check, "sources unchanged during run", source_identities() == report["sources"])
            checks.demand(check, "roundtrip file read matches intended bytes",
                          report["checkpoint"]["written_identity"] == report["checkpoint"]["read_identity"])
            checks.demand(check, "output directory exclusively created", True)
        checked(8, identities)
        report["stage"] = "complete"
        report["complete"] = True
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        # Commit marker comes last; a complete report alone is not a complete package.
        identities_out = {"checkpoint.json": report["checkpoint"]["read_identity"]}
        for name in ("progress.json", "report.json"):
            intended = write_json(output / name, report, exclusive=(name == "report.json"))
            actual = digest((output / name).read_bytes())
            require(actual == intended, "Result write identity differs: " + name)
            identities_out[name] = actual
        write_json(output / "manifest.json", {"schema": "lab73-manifest-v1", "complete": True,
                   "sources": report["sources"], "artifacts": identities_out}, exclusive=True)
        return {"complete": True, "output": str(output), "checks": 8,
                "costs": costs, "logical_payload_peak_bytes": report["checks"][4]["replayed_peak_bytes"]}, 0
    except BaseException as error:
        if report["stage"] == "complete":
            report["stage"] = "save_result_package"
            report["checks"][7]["status"] = "failed"
            report["checks"][7]["details"].append({"label": "result package committed", "passed": False})
        report["complete"] = False
        report["failure"] = {"type": type(error).__name__, "message": str(error),
                             "stage": report["stage"], "traceback": traceback.format_exc()}
        if active_check is not None:
            active_check["status"] = "failed"
        # Every mechanism received report-owned sinks, retaining partial rows and costs.
        for name, value in (("failure.json", report["failure"]), ("progress.json", report)):
            try:
                write_json(output / name, value)
            except BaseException as save_error:
                print("Could not preserve " + name + ": " + repr(save_error), file=sys.stderr)
        return {"complete": False, "output": str(output), "failure": report["failure"],
                "costs": report["costs"]}, 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="One fixed standard-library simulation")
    run_parser.add_argument("--output", required=True)
    verify_parser = sub.add_parser("verify", help="Read saved JSON/identities only; no mechanisms")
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
