"""One owned child, with explicit flush + os._exit(73) fault boundaries."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

from controller import Controller
from runtime import Inputs, Stop, canonical, read_json, require, write_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--directory", required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--boundary", default="")
    parser.add_argument("--role", choices=["normal", "A", "B"], default="normal")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="strict")
    sys.stderr.reconfigure(encoding="utf-8", errors="strict")
    started = time.monotonic()
    directory = Path(args.directory).resolve()
    route = read_json(directory / "route.json")
    inputs = Inputs(args.input)
    deadline = started + inputs.config["limits"]["worker_wall_ms"] / 1000
    emitted_bytes = 0
    def trace(**value):
        nonlocal emitted_bytes
        raw = canonical({"session_id": args.session, "pid": os.getpid(), **value}) + b"\n"
        require(len(raw) <= inputs.config["limits"]["worker_line_bytes"] and
                emitted_bytes + len(raw) <= inputs.config["limits"]["worker_stdout_bytes"],
                "protocol_limit", "worker_output_limit")
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        emitted_bytes += len(raw)
    def fault(boundary):
        if boundary == args.boundary:
            trace(kind="controlled_exit", boundary=boundary, exit_code=73)
            os._exit(73)
    def signal(name):
        write_json(directory / "barriers" / (name + ".json"),
                   {"run_id": route["run_id"], "session_id": args.session, "signal": name})
    def await_signal(name, expected_session=None):
        path = directory / "barriers" / (name + ".json")
        while time.monotonic() < deadline:
            try:
                value = read_json(path) if path.exists() else None
            except (FileNotFoundError, PermissionError):
                value = None
            if value is not None:
                require(value["run_id"] == route["run_id"] and value["signal"] == name
                        and (expected_session is None or value["session_id"] == expected_session),
                        "barrier_error", "barrier_binding")
                return
            time.sleep(0.01)
        raise Stop("worker_deadline", "barrier_timeout:" + name)
    def after_admit():
        if args.role == "A":
            signal("admitted-A")
            await_signal("continue-A", "parent")
    controller = Controller(inputs, directory, route, args.session, args.resume, trace, fault, after_admit)
    outcome, detail = "worker_error", ""
    try:
        trace(kind="worker_started", recovery=args.resume, role=args.role,
              executable=sys.executable, base_executable=sys._base_executable,
              prefix=sys.prefix, python=sys.version.split()[0],
              validator_file=sys.modules["jsonschema"].__file__)
        controller.open()
        if args.role in ("A", "B"):
            require(len(controller.ledger.events) == 1, "barrier_error", "initial_revision_not_one")
            signal("read-" + args.role)
            await_signal("permit-" + args.role, "parent")
        outcome = controller.execute()
    except Stop as exc:
        outcome, detail = exc.outcome, exc.detail
    except Exception as exc:
        outcome, detail = "worker_error", type(exc).__name__ + ":" + str(exc)
    finally:
        state = controller.ledger.state if controller.ledger is not None else None
        if outcome == "state_integrity_error":
            state = None
        result = {"session_id": args.session, "pid": os.getpid(), "outcome": outcome, "detail": detail,
                  "state": state, "counts": state["counters"] if state else None,
                  "cache_action": controller.cache_action, "message_paths": controller.message_paths,
                  "elapsed_seconds": time.monotonic() - started, "model_requests_started": 0}
        controller.close()
        write_json(directory / "workers" / (args.session + ".json"), result)
        if args.role == "B":
            signal("done-B")
        trace(kind="worker_result", outcome=outcome, counts=result["counts"])
    return 0 if outcome == "final_submitted" else 2


if __name__ == "__main__":
    raise SystemExit(main())
