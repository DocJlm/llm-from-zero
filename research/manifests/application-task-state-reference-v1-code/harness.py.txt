"""Own bounded worker processes and apply explicit post-exit teaching faults."""
import concurrent.futures
import copy
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
from pathlib import Path

from runtime import Backend, Inputs, Ledger, Stop, canonical, connect, read_json, require, sha, write_json

HERE = Path(__file__).resolve().parent


def journal_observation(directory):
    records = []
    for name in ("state.sqlite3-journal", "tool.sqlite3-journal"):
        path = directory / name
        records.append({"path": name, "exists": path.exists(),
                        "bytes": path.stat().st_size if path.exists() else None,
                        "interpretation": "file observation only; presence alone does not prove a hot journal"})
    return records


def prepare(inputs, directory, scenario):
    directory.mkdir()
    for name in ("workers", "messages", "raw", "checkpoints", "barriers"):
        (directory / name).mkdir()
    route = {key: scenario[key] for key in ("owner_id", "task_id", "raw_sequence", "limit_overrides",
                                          "tool_profile", "query_behavior", "context_condition")}
    route["run_id"] = scenario["id"]
    write_json(directory / "route.json", route)
    current = inputs.initial_current(route["owner_id"], route["task_id"])
    write_json(directory / "current.json", current)
    limits = {**inputs.config["limits"], **route["limit_overrides"]}
    app = connect(directory / "state.sqlite3", inputs, "state.sql", create=True)
    try:
        ledger = Ledger(app, inputs, inputs.binding(current), limits)
        ledger.append("created", {"binding": ledger.binding})
        checkpoint = ledger.checkpoint_value()
        write_json(directory / "checkpoint.json", checkpoint)
        write_json(directory / "checkpoints/initial-001.json", checkpoint)
    finally:
        app.close()
    tool = connect(directory / "tool.sqlite3", inputs, "tool.sql", create=True)
    seeded, trace = [], []
    try:
        if scenario["seed_backend"] != "none":
            owner, task = route["owner_id"], route["task_id"]
            if scenario["seed_backend"] == "other_owner":
                owner = "owner-B" if owner == "owner-A" else "owner-A"
            if scenario["seed_backend"] == "other_task":
                task = "TS02"
            name = ("raw/TS01-save-different.bin" if scenario["seed_backend"] == "same_key_different_request"
                    else f"raw/{task}-save.bin")
            proposal = read_json(inputs.directory / name)
            request = inputs.request(owner, proposal)
            backend = Backend(tool, inputs, trace=lambda **value: trace.append(value))
            receipt = backend.save(request)
            seeded.append({"request": request, "receipt": receipt, "input_path": name})
    finally:
        tool.close()
    write_json(directory / "seed.json", {"seeded": seeded, "trace": trace, "scope": "parent setup, excluded from worker body count"})
    return route, seeded


def authority_audit(inputs, directory, route):
    db = connect(directory / "state.sqlite3", inputs, "state.sql")
    try:
        ledger = Ledger(db, inputs, inputs.binding(inputs.initial_current(route["owner_id"], route["task_id"])),
                        {**inputs.config["limits"], **route["limit_overrides"]})
        ledger.load()
        return {"state": ledger.state, "last_event_seq": len(ledger.events),
                "last_event_sha256": ledger.events[-1]["event_sha256"]}
    finally:
        db.close()


def mutate_after_exit(inputs, directory, scenario, route):
    """Only after the exact owned child has returned73 with its expected marker."""
    audit = authority_audit(inputs, directory, route)
    changes = []
    policy = scenario["policy_change"]
    if policy != "none":
        path = directory / "current.json"
        before = path.read_bytes()
        current = read_json(path)
        if policy == "task-v2":
            current["task"]["task_revision"] = "v2"
        elif policy == "source-v2":
            # This string and its hash are already frozen authored material.
            patch = next(c["value"] for c in read_json(inputs.directory / "policy-changes.json") if c["id"] == policy)
            next(row for row in current["documents"] if row["doc_id"] == patch["doc_id"]).update(patch)
        elif policy == "acl-revoked":
            next(row for row in current["documents"] if row["doc_id"] == "T01")["allow_groups"] = ["teacher"]
        elif policy == "memory-revoked":
            next(row for row in current["memories"] if row["memory_id"] == "M01")["revoked"] = True
        else:
            raise Stop("harness_error", "unknown_policy")
        write_json(path, current)
        changes.append({"target": "current.json", "change": policy, "before_sha256": sha(before),
                        "after_sha256": sha(path.read_bytes()), "before": read_json_bytes(before), "after": current})
    tamper = scenario["tamper"]
    checkpoint = directory / "checkpoint.json"
    if tamper.startswith("checkpoint_"):
        before = checkpoint.read_bytes()
        if tamper == "checkpoint_bad":
            checkpoint.write_bytes(b"{broken")
        elif tamper == "checkpoint_missing":
            checkpoint.unlink()
        elif tamper == "checkpoint_wrong_task":
            value = read_json(checkpoint)
            value["task_id"] = "TS99"
            write_json(checkpoint, value)
        elif tamper == "checkpoint_old":
            checkpoint.write_bytes((directory / "checkpoints/initial-001.json").read_bytes())
        changes.append({"target": "checkpoint.json", "change": tamper, "before_hex": before.hex(),
                        "after_hex": checkpoint.read_bytes().hex() if checkpoint.exists() else None})
    elif tamper != "none":
        target = "tool.sqlite3" if tamper.startswith("artifact_") else "state.sqlite3"
        db = sqlite3.connect(directory / target, autocommit=True)
        key = (route["owner_id"], route["task_id"])
        try:
            db.execute("PRAGMA foreign_keys=OFF")
            if tamper == "artifact_missing":
                before = db.execute("SELECT artifact_id,content_bytes,content_sha256 FROM artifacts WHERE owner_id=? AND task_id=?", key).fetchall()
                sql = "DELETE FROM artifacts WHERE owner_id=? AND task_id=?"
                db.execute("BEGIN IMMEDIATE")
                db.execute(sql, key)
                db.execute("COMMIT")
            elif tamper == "artifact_drift":
                before = db.execute("SELECT artifact_id,content_bytes,content_sha256 FROM artifacts WHERE owner_id=? AND task_id=?", key).fetchall()
                require(len(before) == 1, "harness_error", "artifact_target_count")
                sql = "UPDATE artifacts SET content_bytes=? WHERE artifact_id=?"
                db.execute("BEGIN IMMEDIATE")
                db.execute(sql, (before[0][1] + b" ", before[0][0]))
                db.execute("COMMIT")
            elif tamper == "event_gap":
                sql = "DELETE FROM events WHERE owner_id=? AND task_id=? AND seq=2"
                before = db.execute("SELECT seq,event_json,event_sha256 FROM events WHERE owner_id=? AND task_id=? AND seq=2", key).fetchall()
                db.execute(sql, key)
            elif tamper == "event_unknown_kind":
                before = db.execute("SELECT seq,event_json,event_sha256 FROM events WHERE owner_id=? AND task_id=? AND seq=2", key).fetchall()
                event = read_json_bytes(before[0][1])
                event["kind"] = "unknown"
                sql = "UPDATE events SET event_json=? WHERE owner_id=? AND task_id=? AND seq=2"
                db.execute(sql, (canonical(event), *key))
            elif tamper == "event_hash_drift":
                before = db.execute("SELECT seq,event_json,event_sha256 FROM events WHERE owner_id=? AND task_id=? AND seq=2", key).fetchall()
                sql = "UPDATE events SET event_sha256=? WHERE owner_id=? AND task_id=? AND seq=2"
                db.execute(sql, ("0" * 64, *key))
            elif tamper == "projection_mismatch":
                before = db.execute("SELECT last_event_seq,state_json,state_sha256 FROM tasks WHERE owner_id=? AND task_id=?", key).fetchall()
                state = read_json_bytes(before[0][1])
                state["counters"]["proposals_admitted"] = 7
                sql = "UPDATE tasks SET state_json=? WHERE owner_id=? AND task_id=?"
                db.execute(sql, (canonical(state), *key))
            elif tamper == "event_order":
                before = db.execute("SELECT seq,event_json,event_sha256 FROM events WHERE owner_id=? AND task_id=? AND seq IN (2,3) ORDER BY seq", key).fetchall()
                require(len(before) == 2, "harness_error", "event_targets")
                sql = "UPDATE events SET event_json=? WHERE owner_id=? AND task_id=? AND seq=?"
                db.execute("BEGIN IMMEDIATE")
                db.execute(sql, (before[1][1], *key, 2))
                db.execute(sql, (before[0][1], *key, 3))
                db.execute("COMMIT")
            else:
                raise Stop("harness_error", "unknown_tamper")
            encoded = [[{"bytes_hex": x.hex()} if isinstance(x, bytes) else x for x in row] for row in before]
            changes.append({"target": target, "change": tamper, "sql": sql, "scope": list(key), "before_rows": encoded,
                            "foreign_keys_disabled_on_maintenance_connection_only": True})
        finally:
            if db.in_transaction:
                db.execute("ROLLBACK")
            db.close()
    value = {"pre_tamper_audit": audit, "changes": changes}
    write_json(directory / "changes.json", value)
    return value


def read_json_bytes(value):
    from runtime import strict_json
    return strict_json(value)


class Driver:
    def __init__(self, inputs, worker_input, directory, scenario, route, deadline):
        self.inputs, self.worker_input, self.directory = inputs, worker_input, directory
        self.scenario, self.route, self.deadline = scenario, route, deadline
        self.handles, self.records, self.barrier_events = [], [], []

    def start(self, boundary="", resume=False, role="normal"):
        limits = self.inputs.config["limits"]
        require(len(self.handles) < limits["worker_launches"] and time.monotonic() < self.deadline,
                "parent_deadline", "launch_budget")
        session = "session-" + uuid.uuid4().hex
        # Windows venv python.exe is a redirector and has a different PID from
        # its interpreter child. Launch the verified base interpreter directly
        # while preserving venv discovery exactly as that redirector does.
        executable = sys.executable
        env = os.environ.copy()
        if os.name == "nt" and sys.prefix != sys.base_prefix:
            executable = sys._base_executable
            require(Path(executable).is_file(), "harness_error", "missing_base_interpreter")
            env["__PYVENV_LAUNCHER__"] = sys.executable
        command = [executable, "-X", "utf8", "-B", "-u", str(HERE / "worker.py"), "--input", str(self.worker_input),
                   "--directory", str(self.directory), "--session", session, "--role", role]
        if boundary:
            command.extend(["--boundary", boundary])
        if resume:
            command.append("--resume")
        started = time.monotonic()
        env["PYTHONIOENCODING"] = "utf-8"
        process = subprocess.Popen(command, cwd=HERE, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                                   env=env)
        handle = {"process": process, "session": session, "started": started, "boundary": boundary,
                  "resume": resume, "role": role, "executable": executable}
        self.handles.append(handle)
        return handle

    def collect(self, handle):
        process = handle["process"]
        limits = self.inputs.config["limits"]
        timeout = max(0, min(self.deadline - time.monotonic(),
                            limits["worker_wall_ms"] / 1000 - (time.monotonic() - handle["started"])))
        timed_out = False
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            if process.poll() is None:
                process.kill()
            stdout, stderr = process.communicate()
        session = handle["session"]
        (self.directory / "workers" / (session + ".stdout.bin")).write_bytes(stdout)
        (self.directory / "workers" / (session + ".stderr.bin")).write_bytes(stderr)
        messages, protocol_error = [], None
        if len(stdout) > limits["worker_stdout_bytes"] or len(stderr) > limits["worker_stderr_bytes"]:
            protocol_error = "output_limit"
        else:
            try:
                for line in stdout.splitlines():
                    require(len(line) <= limits["worker_line_bytes"], "protocol_limit", "line_limit")
                    value = read_json_bytes(line)
                    require(value["session_id"] == session and value["pid"] == process.pid, "protocol_error", "process_identity")
                    messages.append(value)
            except (Stop, ValueError, KeyError) as exc:
                protocol_error = str(exc)
        result_file = self.directory / "workers" / (session + ".json")
        result = read_json(result_file) if result_file.exists() else None
        record = {"session_id": session, "pid": process.pid, "role": handle["role"],
                  "direct_executable": handle["executable"],
                  "resume": handle["resume"], "requested_boundary": handle["boundary"],
                  "exit_code": process.returncode, "timed_out": timed_out, "protocol_error": protocol_error,
                  "elapsed_seconds": time.monotonic() - handle["started"], "stdout_bytes": len(stdout),
                  "stderr_bytes": len(stderr), "stdout_sha256": sha(stdout), "stderr_sha256": sha(stderr),
                  "messages": messages, "result": result, "journals_after_exit": journal_observation(self.directory)}
        write_json(self.directory / "workers" / (session + ".parent.json"), record)
        return record

    def wait_barrier(self, name, session):
        path = self.directory / "barriers" / (name + ".json")
        while time.monotonic() < self.deadline:
            try:
                value = read_json(path) if path.exists() else None
            except (FileNotFoundError, PermissionError):
                # Atomic replacement can briefly be unreadable on Windows.
                # Retry this same signal within the original deadline.
                value = None
            if value is not None:
                require(value == {"run_id": self.route["run_id"], "session_id": session, "signal": name},
                        "barrier_error", "barrier_binding")
                self.barrier_events.append({"observed": name, "session_id": session})
                return
            if any(h["process"].poll() is not None and not (self.directory / "barriers" / (name + ".json")).exists()
                   for h in self.handles if h["session"] == session):
                raise Stop("barrier_error", "worker_exited_before:" + name)
            time.sleep(0.01)
        raise Stop("parent_deadline", "barrier_timeout:" + name)

    def permit(self, name):
        write_json(self.directory / "barriers" / (name + ".json"),
                   {"run_id": self.route["run_id"], "session_id": "parent", "signal": name})
        self.barrier_events.append({"issued": name, "session_id": "parent"})

    def execute(self):
        change_record, failure = None, None
        try:
            if self.scenario["concurrent_stale_writer"]:
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    a, b = self.start(role="A"), self.start(role="B")
                    fa, fb = pool.submit(self.collect, a), pool.submit(self.collect, b)
                    self.wait_barrier("read-A", a["session"])
                    self.wait_barrier("read-B", b["session"])
                    self.permit("permit-A")
                    self.wait_barrier("admitted-A", a["session"])
                    self.permit("permit-B")
                    self.wait_barrier("done-B", b["session"])
                    second = fb.result()
                    require(second["exit_code"] == 2 and second["result"] is not None and
                            second["result"]["outcome"] == "stale_writer", "barrier_error", "secondary_outcome")
                    self.permit("continue-A")
                    primary = fa.result()
                    self.records.extend([primary, second])
            else:
                exit_index, reopen_index = 0, 0
                while True:
                    boundary = self.scenario["exits"][exit_index] if exit_index < len(self.scenario["exits"]) else ""
                    handle = self.start(boundary, resume=bool(self.handles))
                    record = self.collect(handle)
                    self.records.append(record)
                    require(not record["timed_out"] and record["protocol_error"] is None,
                            "harness_error", "timeout_or_protocol_error")
                    if boundary:
                        markers = [x for x in record["messages"] if x["kind"] == "controlled_exit"]
                        require(record["exit_code"] == 73 and len(markers) == 1 and markers[0]["boundary"] == boundary,
                                "harness_error", "controlled_exit_not_observed")
                        # Do not open an uncommitted DB merely to audit a crash:
                        # the next worker must perform that recovery itself.
                        if self.scenario["tamper"] != "none" or self.scenario["policy_change"] != "none":
                            require(change_record is None, "harness_error", "repeated_mutation")
                            change_record = mutate_after_exit(self.inputs, self.directory, self.scenario, self.route)
                        exit_index += 1
                        continue
                    require(record["exit_code"] in (0, 2) and record["result"] is not None,
                            "harness_error", "missing_terminal_worker_result")
                    if record["exit_code"] == 0 and reopen_index < self.scenario["terminal_reopens"]:
                        reopen_index += 1
                        continue
                    break
        except Exception as exc:
            failure = {"type": type(exc).__name__, "detail": str(exc)}
        finally:
            for handle in self.handles:
                process = handle["process"]
                if process.poll() is None:
                    process.kill()
                    process.communicate()
            present = {record["session_id"] for record in self.records}
            for handle in self.handles:
                saved = self.directory / "workers" / (handle["session"] + ".parent.json")
                if handle["session"] not in present and saved.exists():
                    self.records.append(read_json(saved))
            write_json(self.directory / "parent.json", {"workers": self.records, "failure": failure,
                "changes": change_record, "barrier_events": self.barrier_events,
                "scope": "Only owned child processes; parent monotonic deadline includes all restarts."})
        return {"workers": self.records, "failure": failure, "changes": change_record, "barrier_events": self.barrier_events}


def diagnostics(inputs, directory, route):
    db = connect(directory / "tool.sqlite3", inputs, "tool.sql")
    try:
        artifacts = [{"artifact_id": row[0], "owner_id": row[1], "task_id": row[2], "operation_id": row[3],
                      "content_hex": row[4].hex(), "stored_sha256": row[5], "actual_sha256": sha(row[4])}
                     for row in db.execute("SELECT artifact_id,owner_id,task_id,operation_id,content_bytes,content_sha256 FROM artifacts ORDER BY artifact_id")]
        receipts = [{"owner_id": row[0], "task_id": row[1], "operation_id": row[2], "request_sha256": row[3],
                     "artifact_id": row[4], "receipt": read_json_bytes(row[5]),
                     "stored_sha256": row[6], "actual_sha256": sha(row[5])}
                    for row in db.execute("SELECT * FROM receipts ORDER BY owner_id,task_id,operation_id")]
    finally:
        db.close()
    return {"artifacts": artifacts, "receipts": receipts,
            "primary_owner_task_artifacts": sum(a["owner_id"] == route["owner_id"] and a["task_id"] == route["task_id"] for a in artifacts),
            "scope": "Parent diagnostic after workers stop; never passed to controller recovery or model messages."}
