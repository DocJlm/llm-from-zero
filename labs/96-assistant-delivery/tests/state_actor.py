"""Disposable fault actor. Hooks exist here, never in user JSON or the app CLI."""

import argparse
import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from llm_study_assistant.jsonio import AppError, canonical, sha
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.store import connect


def durable(path, value):
    with path.open("wb") as stream:
        stream.write(canonical(value))
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--plan", required=True, type=Path)
    args = parser.parse_args(); plan = json.loads(args.plan.read_bytes())
    control = args.plan.parent
    reader = None
    marker = dict(actor_pid=os.getpid(), code=plan.get("fault", {}).get("private_harness_hook"))
    trace = []
    def sql(statement):
        # Enough to distinguish an attempted COMMIT and subsequent explicit
        # ROLLBACK, without expanding every BLOB into duplicate SQL prose.
        words = statement.strip().split()
        summary = statement if words and words[0] in ("BEGIN", "COMMIT", "ROLLBACK") else " ".join(words[:3])
        trace.append(dict(sql=summary, full_statement_sha256=sha(statement.encode("utf-8")), monotonic_ns=time.monotonic_ns()))
        durable(control / "sql-trace.json", trace)

    def exit_marker(app, **extra):
        durable(control / "fault-marker.json", dict(marker, in_transaction=app.store.connection.in_transaction, **extra))
        os._exit(73)

    try:
        with Runtime(plan["workspace"], writable=True) as app:
            if plan.get("mode") == "open_only":
                durable(control / "outcome.json", dict(opened=True, actor_pid=os.getpid()))
                return 0
            if plan.get("mode") == "hold_writer":
                durable(control / "writer-ready.json", dict(actor_pid=os.getpid(), actual_lock_held=app.store.lock.in_transaction))
                deadline = time.monotonic() + 15
                while not (control / "release-writer").exists():
                    if time.monotonic() >= deadline:
                        raise AppError("harness_deadline")
                    time.sleep(.01)
                durable(control / "outcome.json", dict(released=True, actor_pid=os.getpid()))
                return 0
            app.store.connection.set_trace_callback(sql)
            fault = plan["fault"]
            hook = fault["private_harness_hook"]
            original_transaction = app.store.transaction

            @contextmanager
            def note_transaction():
                nonlocal reader
                with original_transaction() as con:
                    if hook == "note_after_begin":
                        exit_marker(app)
                    yield con
                    if hook == "note_before_commit":
                        durable(control / "fault-marker.json", dict(marker, in_transaction=con.in_transaction))
                        if fault["action"] == "flush_marker_then_os_exit_73":
                            os._exit(73)
                        if fault["action"] == "raise_controlled_exception":
                            raise AppError("controlled_before_commit")
                        if fault["action"] == "harness_reader_holds_snapshot_through_busy_timeout":
                            reader = connect(Path(plan["workspace"]) / "app.sqlite3", readonly=True)
                            reader.execute("BEGIN")
                            previous_notes = reader.execute("SELECT count(*) FROM notes").fetchone()[0]
                            durable(control / "reader-held.json", dict(in_transaction=reader.in_transaction, previous_notes=previous_notes))
                if hook == "note_after_commit_before_reply":
                    exit_marker(app)

            original_stage = app._stage
            @contextmanager
            def stage(attempt_id, name, checkpoint):
                if hook == "attempt_after_accept_before_work" and name == "allowed_view":
                    exit_marker(app, attempt_id=attempt_id)
                if hook == "candidate_raw_before_check" and name == "check":
                    exit_marker(app, attempt_id=attempt_id)
                with original_stage(attempt_id, name, checkpoint):
                    yield

            if hook.startswith("note_"):
                app.store.transaction = note_transaction
            app._stage = stage
            captured_processes = []
            import subprocess
            real_popen = subprocess.Popen
            def capturing_popen(*args, **kwargs):
                process = real_popen(*args, **kwargs)
                captured_processes.append(process)
                return process
            original_exchange = app.network.exchange
            def exchange(*args, **kwargs):
                checkpoint = kwargs["checkpoint"]
                def controlled_checkpoint():
                    checkpoint()
                    result = app.network.last_result
                    if (hook == "generation_after_grant_before_end" and result and result["role"] == "generate"
                            and result["granted"] and (control / "server-received.json").exists()):
                        process = captured_processes[-1]
                        assert process.pid == result["worker"]["pid"] and process.poll() is None
                        durable(control / "observer-request.json", dict(marker, network_pid=process.pid,
                                                                        network_poll=None, network_ready=result["worker"]["ready"]))
                        deadline = time.monotonic() + 3
                        while not (control / "observer-ready").exists():
                            assert process.poll() is None, "network child ended before the observer gate"
                            if time.monotonic() >= deadline:
                                raise AppError("harness_observer_deadline")
                            time.sleep(.01)
                        exit_marker(app, network_pid=process.pid, network_poll=process.poll(), grant_ns=result["worker"]["grant_ns"])
                kwargs["checkpoint"] = controlled_checkpoint
                return original_exchange(*args, **kwargs)
            app.network.exchange = exchange
            with patch("llm_study_assistant.network.subprocess.Popen", side_effect=capturing_popen):
                try:
                    target = plan["target"]
                    result = getattr(app, target["action"])(target["input"])
                    durable(control / "outcome.json", dict(result=result, in_transaction=app.store.connection.in_transaction))
                except AppError as exc:
                    durable(control / "outcome.json", dict(error_code=exc.code, outcome=exc.outcome,
                                                          in_transaction=app.store.connection.in_transaction))
                finally:
                    if reader is not None:
                        reader.execute("ROLLBACK")
                        reader.close()
    except AppError as exc:
        durable(control / "outcome.json", dict(error_code=exc.code, outcome=exc.outcome, actor_pid=os.getpid()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
