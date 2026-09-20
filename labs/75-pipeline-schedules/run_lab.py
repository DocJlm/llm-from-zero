"""Generate four fixed event simulations, or inspect a saved package without replay."""
if not __debug__:
    raise RuntimeError("Lab75 requires normal Python execution; -O is unsupported")

import argparse
import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import protocol


def now():
    return datetime.now(timezone.utc).isoformat()


def execute(output):
    directory = Path(output).resolve()
    # No module with scheduling/rendering behavior is imported on the verify branch.
    # Refuse an existing directory before attempting any simulated event.
    directory.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": "lab75-report-v1", "complete": False, "stage": "preflight", "started_at": now(),
        "environment": {"python": sys.version, "executable": sys.executable,
                        "platform": platform.platform(), "working_directory": str(Path.cwd())},
        "meaning": "Integer assumed-time simulation; F/B labels are not model calls; no measured hardware performance.",
        "fixture": {}, "sources": {},
        "cases": [{"id": key, "case_id": key.split("/")[0], "schedule": key.split("/")[1],
                   "status": "pending", "calls": {"attempted": 0, "completed": 0},
                   "timeline": {}, "checks": []} for key in protocol.CASE_KEYS],
        "costs": {"simulations": {"attempted": 0, "completed": 0},
                  "events": {"attempted": 0, "completed": 0},
                  "zero_work": dict.fromkeys(protocol.ZERO_FIELDS, 0)},
        "render_calls": {"attempted": 0, "completed": 0}, "package_checks": [],
    }
    active_case = None

    def persist():
        # Read only already-held partial counters; never reconstruct or replay a timeline.
        for key in ("attempted", "completed"):
            report["costs"]["simulations"][key] = sum(c["calls"][key] for c in report["cases"])
            report["costs"]["events"][key] = sum(c["timeline"].get("event_calls", {}).get(key, 0)
                                                 for c in report["cases"])
        protocol.write_json(directory / "progress.json", report)

    def package_check(name, condition):
        report["package_checks"].append({"name": name, "passed": bool(condition)})
        protocol.require(condition, name)

    try:
        persist()
        report["sources"] = protocol.source_identities()
        fixture, raw_config = protocol.load_config()
        report["fixture"] = fixture
        report["input_identity"] = protocol.digest(raw_config)
        with (directory / "input.json").open("xb") as stream:
            stream.write(raw_config)
        package_check("fixed four cases and dimensions", fixture["stage_count"] == 4 and
                      fixture["microbatch_count"] == 8 and
                      [f"{c['id']}/{s}" for c in fixture["cases"] for s in fixture["schedules"]] ==
                      list(protocol.CASE_KEYS))
        package_check("positive integer assumed durations", all(type(v) is int and v > 0
                      for c in fixture["cases"] for field in ("forward_duration", "backward_duration")
                      for v in c[field]) and all(len(c[field]) == 4 for c in fixture["cases"]
                      for field in ("forward_duration", "backward_duration")))
        package_check("zero real work fixed budget", all(fixture["budget"][key] == 0 for key in protocol.ZERO_FIELDS)
                      and fixture["budget"]["timelines"] == 4 and fixture["budget"]["events_per_timeline"] == 64
                      and fixture["budget"]["total_events"] == 256 and fixture["budget"]["simulations_per_timeline"] == 1)
        persist()
        import scheduler
        import checker
        import renderer

        durations_by_id = {case["id"]: case for case in fixture["cases"]}
        for case in report["cases"]:
            active_case = case
            report["stage"] = "simulate:" + case["id"]
            case["status"] = "running"
            case["calls"]["attempted"] += 1
            persist()
            scheduler.simulate(fixture, durations_by_id[case["case_id"]], case["schedule"], case["timeline"], persist)
            case["calls"]["completed"] += 1
            case["status"] = "checking"
            report["stage"] = "check_saved_relations:" + case["id"]
            persist()
            # The checker is a relation audit of this one saved timeline, not another scheduler.
            # Its detail list belongs to report before any check, so exceptions retain prior details.
            checker.check_timeline(fixture, durations_by_id[case["case_id"]], case["schedule"],
                                   case["timeline"], case["checks"])
            case["status"] = "complete"
            persist()
        active_case = None
        report["stage"] = "check_total_budget"
        package_check("four completed single simulations", report["costs"]["simulations"] ==
                      {"attempted": 4, "completed": 4})
        package_check("256 started and completed simulated events", report["costs"]["events"] ==
                      {"attempted": 256, "completed": 256})
        package_check("zero actual model and communication work", report["costs"]["zero_work"] ==
                      dict.fromkeys(protocol.ZERO_FIELDS, 0))
        package_check("sources unchanged after simulations", protocol.source_identities() == report["sources"])
        persist()

        report["stage"] = "render_saved_arrays"
        report["render_calls"]["attempted"] += 1
        persist()
        page = renderer.render(report, (protocol.LAB / "viewer.html").read_bytes())
        report["render_calls"]["completed"] += 1
        persist()
        report["stage"] = "save_html"
        with (directory / "timeline.html").open("xb") as stream:
            stream.write(page)
        package_check("saved HTML matches rendered bytes", (directory / "timeline.html").read_bytes() == page)
        report["visualization"] = {"file": "timeline.html", **protocol.digest(page)}
        package_check("source identity unchanged before final publication", protocol.source_identities() == report["sources"])

        report["stage"] = "complete"
        report["complete"] = True
        report["finished_at"] = now()
        persist()
        protocol.write_json(directory / "report.json", report, exclusive=True)
        # Completion also requires final byte identities and successful manifest publication.
        # This remains inside the failure handler: no successful package is declared on write error.
        protocol.require((directory / "report.json").read_bytes() == (directory / "progress.json").read_bytes(),
                         "Final report and progress bytes differ")
        artifacts = {name: protocol.digest((directory / name).read_bytes())
                     for name in ("input.json", "report.json", "progress.json", "timeline.html")}
        protocol.write_json(directory / "manifest.json", {"schema": "lab75-manifest-v1", "complete": True,
                            "sources": report["sources"], "artifacts": artifacts}, exclusive=True)
        return {"complete": True, "directory": str(directory), "timelines": 4, "simulated_events": 256,
                "actual_model_forward_backward": 0, "html_from_saved_arrays": "timeline.html"}
    except BaseException as error:
        failed_stage = report["stage"]
        report["complete"] = False
        report["stage"] = "failed"
        report["failed_stage"] = failed_stage
        report["finished_at"] = now()
        if active_case is not None:
            active_case["status"] = "failed"
        report["failure"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        # Preserve partial events and completed earlier cases without executing any recovery simulation.
        # A hard kill or storage failure can prevent these best-effort writes; README makes that limit explicit.
        for path, value in ((directory / "failure.json", report["failure"]),):
            try:
                protocol.write_json(path, value)
            except BaseException as save_error:
                print("Could not save failure marker: " + repr(save_error), file=sys.stderr)
        try:
            persist()
        except BaseException as save_error:
            print("Could not save partial progress: " + repr(save_error), file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser(description="Four fixed pipeline simulations; no real model or communication")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Write a new directory; never overwrite")
    run.add_argument("--output", required=True)
    verify = commands.add_parser("verify", help="Read hashes and saved declarations only; do not replay")
    verify.add_argument("--result", required=True)
    args = parser.parse_args()
    result = execute(args.output) if args.command == "run" else protocol.verify_saved(args.result)
    print(protocol.encode(result).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
