"""Frozen state cases with real actor exits and SQLite transactions.

Only disposable databases are corrupted. This is not power-loss testing.
"""

import argparse
import copy
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

from llm_study_assistant.jsonio import AppError, canonical, obj, sha
from llm_study_assistant.resources import data, source_manifest
from llm_study_assistant.runtime import Runtime
from process_observer import ProcessObserver
from run_core import resolve
from run_network import WirePeer


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_bytes()) if path.exists() else None


def start_actor(control, plan):
    control.mkdir()
    path = control / "plan.json"; write(path, plan)
    env = os.environ.copy()
    executable = sys.executable
    if os.name == "nt":
        executable = sys._base_executable
        env["__PYVENV_LAUNCHER__"] = sys.executable
    args = [executable, "-X", "utf8", "-B", str(LAB / "tests/state_actor.py"), "--plan", str(path)]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                            cwd=str(LAB / "tests"))
    return proc, args


def finish_actor(proc, args):
    out, err = proc.communicate(timeout=30)
    return dict(pid=proc.pid, args=args, returncode=proc.returncode,
                stdout=out.decode("utf-8", errors="replace"), stderr=err.decode("utf-8", errors="replace"),
                terminal_confirmed=proc.poll() is not None)


def wait_marker(path, process, seconds=10):
    deadline = time.monotonic() + seconds
    while not path.exists():
        assert process.poll() is None, "owned actor ended before its live marker"
        assert time.monotonic() < deadline, "marker observation timeout; process is still live"
        time.sleep(.01)
    return load(path)


def effects(workspace):
    with Runtime(workspace) as reader, reader.store.snapshot() as con:
        names = ("attempts", "events", "packets", "raw_artifacts", "checks", "drafts", "notes", "note_revisions", "operations", "reviews")
        return {table: con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in names}


def run_case(path, out):
    case = load(path)
    observations = {}
    processes = []
    peer = None
    observer = None
    reader_for_stub = None
    failures = []
    started = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="lab96-state-") as temp:
        base = Path(temp).resolve()
        assert base.parent == Path(tempfile.gettempdir()).resolve() and base.name.startswith("lab96-state-")
        workspace = base / "workspace"
        try:
            values = {}
            with Runtime(workspace, initialize=True) as app:
                for step in case["setup"]:
                    if step["action"] in ("create_task", "ask_wait"):
                        values[step["name"]] = getattr(app, step["action"])(step["input"])
                    elif step["action"] == "start_owned_loopback_stub":
                        stub_case = copy.deepcopy(load(LAB / "fixtures/network/n29.json"))
                        stub_case["application_request"] = case["target_operation"]["input"]
                        stub_case["controls"] = {}
                        peer = WirePeer(stub_case, path)
                        values[step["name"]] = dict(port=peer.port)
                    elif step["action"] == "configure_stub_profile":
                        profile = load(path.parent / step["profile_template"])
                        profile["port"] = values["stub"]["port"]
                        values[step["name"]] = app.configure_model(obj("model_configure", operation_id="state-model-profile",
                                                                      expected_config_sha256=app.status()["config_sha256"], generation_profile=profile))
                    else:
                        raise AssertionError(step["action"])
            observations["setup_results"] = values
            observations["before_counts"] = effects(workspace)
            target = dict(case["target_operation"], input=resolve(case["target_operation"]["input"], values))
            control = base / "actor"
            plan = dict(workspace=str(workspace), fault=case["fault"], target=target)
            cid = case["case_id"]
            if cid in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
                if peer:
                    reader_for_stub = Runtime(workspace)
                    peer.app = reader_for_stub
                    peer.start()
                proc, args = start_actor(control, plan); processes.append(proc)
                if cid == "S08":
                    deadline = time.monotonic() + 10
                    while not any(r["path"] == "/v1/chat/completions" for r in peer.requests):
                        assert proc.poll() is None and time.monotonic() < deadline
                        assert not peer.errors, peer.errors
                        time.sleep(.01)
                    write(control / "server-received.json", dict(actual_full_generation_requests=1))
                    request = wait_marker(control / "observer-request.json", proc)
                    assert request["actor_pid"] == proc.pid and request["network_poll"] is None
                    assert request["network_ready"]["pid"] == request["network_pid"]
                    observer = ProcessObserver(request["network_pid"])
                    observations["observer"] = dict(pid=request["network_pid"], acquired_while_actor_live=proc.poll() is None,
                                                    initially_live=True, access="SYNCHRONIZE|PROCESS_QUERY_LIMITED_INFORMATION", terminate_access=False)
                    (control / "observer-ready").write_text("ready", encoding="ascii")
                observations["actor"] = finish_actor(proc, args)
                observations["marker"] = load(control / "fault-marker.json")
                observations["outcome"] = load(control / "outcome.json")
                observations["sql_trace"] = load(control / "sql-trace.json")
                observations["reader_held"] = load(control / "reader-held.json")
                if case["fault"]["action"] == "flush_marker_then_os_exit_73":
                    assert proc.returncode == 73 and observations["marker"] is not None
                else:
                    assert proc.returncode == 0
                if cid == "S08":
                    before = sha((workspace / "app.sqlite3").read_bytes())
                    observations["observer"]["live_after_actor_exit"] = observer.wait(0) is None
                    exit_code = observer.wait(8000)
                    assert exit_code is not None, "actual borrowed worker handle did not reach terminal state"
                    after = sha((workspace / "app.sqlite3").read_bytes())
                    observations["observer"].update(exit_code=exit_code, terminal_confirmed=True,
                                                   database_sha_before_wait=before, database_sha_after_wait=after)
                    assert before == after, "business DB changed after writer death while only network child remained"
                    observer.close(); observer = None
                original_request_count = len(peer.requests) if peer else 0
                with Runtime(workspace, writable=True) as recovered:
                    try:
                        receipt = recovered.operation("state-save")
                    except AppError as exc:
                        assert exc.code == "record_missing"
                        receipt = None
                    observations["recovered_receipt"] = receipt
                    if cid in ("S06", "S07", "S08"):
                        with recovered.store.snapshot() as con:
                            accepted = recovered.store.get(con, "requests", "state-request")
                        observations["recovered_attempt"] = recovered.read_attempt(accepted["attempt_id"])
                    if cid == "S03":
                        observations["same_id_again"] = recovered.save_note(target["input"])
                observations["after_counts"] = effects(workspace)
                if peer:
                    observations["generation_requests_before_recovery"] = sum(r["path"] == "/v1/chat/completions" for r in peer.requests[:original_request_count])
                    observations["recovery_generation_requests"] = sum(r["path"] == "/v1/chat/completions" for r in peer.requests[original_request_count:])
                    observations["server_requests"] = peer.requests
                    observations["server_errors"] = peer.errors
                    assert not peer.errors
                expected = case["expected"]
                if "note_revisions" in expected:
                    assert observations["after_counts"]["note_revisions"] == expected["note_revisions"]
                if "receipt_present" in expected:
                    assert (receipt is not None) == expected["receipt_present"]
                if cid == "S03":
                    assert receipt["outcome"] == "committed" and observations["same_id_again"] == receipt and receipt["result_revision"] == 1
                    assert observations["marker"]["in_transaction"] is False
                if cid in ("S04", "S05"):
                    assert observations["outcome"]["outcome"] == "not_committed"
                    assert observations["outcome"]["in_transaction"] is False
                    assert any(t["sql"] == "ROLLBACK" for t in observations["sql_trace"])
                    assert observations["after_counts"]["operations"] == observations["before_counts"]["operations"]
                if cid == "S05":
                    assert observations["reader_held"]["in_transaction"] and observations["outcome"]["error_code"] == "transaction_not_committed"
                    assert any(t["sql"] == "COMMIT" for t in observations["sql_trace"])
                if cid in ("S06", "S07", "S08"):
                    view = observations["recovered_attempt"]
                    assert view["attempt"]["status"] == "interrupted" and observations["after_counts"]["notes"] == 0
                    assert view["draft"] is None
                    if "transport_state" in expected:
                        assert view["attempt"]["transport_state"] == expected["transport_state"]
                    if cid == "S07":
                        fixture = next(f for f in data("replay-fixtures", "ReplayLibrary")["fixtures"] if f["fixture_id"] == "receipt-supported")
                        assert any(a["role"] == "fixture_candidate" and a["sha256"] == fixture["raw_sha256"] and
                                   a["byte_count"] == fixture["raw_bytes"] for a in view["artifacts"])
                    if cid == "S08":
                        assert view["attempt"]["server_cleanup"] == "unknown" and observations["recovery_generation_requests"] == 0
                    else:
                        assert not any(a["role"] == "generation_request" for a in view["artifacts"])
            elif cid == "S09":
                proc, args = start_actor(control, dict(workspace=str(workspace), mode="hold_writer")); processes.append(proc)
                marker = wait_marker(control / "writer-ready.json", proc)
                assert marker["actor_pid"] == proc.pid and marker["actual_lock_held"]
                before = sha((workspace / "app.sqlite3").read_bytes())
                lock_before = (workspace / "writer-lock.sqlite3").stat().st_ino
                proc2, args2 = start_actor(base / "second", dict(workspace=str(workspace), mode="open_only")); processes.append(proc2)
                observations["second_actor"] = finish_actor(proc2, args2)
                outcome = load(base / "second/outcome.json")
                observations["second_outcome"] = outcome
                assert outcome["error_code"] == "workspace_busy"
                assert proc.poll() is None
                assert sha((workspace / "app.sqlite3").read_bytes()) == before
                assert (workspace / "writer-lock.sqlite3").stat().st_ino == lock_before
                observations.update(first_writer_untouched=True, lock_file_deleted=False, database_sha=before,
                                    first_pid=proc.pid, first_still_running_before_release=True)
                (control / "release-writer").write_text("release", encoding="ascii")
                observations["first_actor"] = finish_actor(proc, args)
                assert proc.returncode == 0
            else:
                pristine_sha = sha((workspace / "app.sqlite3").read_bytes())
                copied = base / "fault-copy"
                shutil.copytree(workspace, copied)
                con = sqlite3.connect(copied / "app.sqlite3", autocommit=True)
                try:
                    if cid == "S10":
                        raw = canonical(dict(version="author_unknown_v999"))
                        con.execute("UPDATE metadata SET payload=?,sha256=? WHERE id='schema'", (raw, sha(raw)))
                    elif cid == "S11":
                        aid = values["ask"]["check"]["candidate_artifact_id"]
                        raw = bytes(con.execute("SELECT body FROM raw_artifacts WHERE id=?", (aid,)).fetchone()[0])
                        changed = bytes([raw[0] ^ 1]) + raw[1:]
                        con.execute("UPDATE raw_artifacts SET body=? WHERE id=?", (changed, aid))
                    elif cid == "S12":
                        con.execute("PRAGMA foreign_keys=OFF")
                        con.execute("DELETE FROM packets WHERE id=?", (values["ask"]["packet"]["packet_id"],))
                    else:
                        raise AssertionError(cid)
                finally:
                    con.close()
                corrupt_sha = sha((copied / "app.sqlite3").read_bytes())
                try:
                    with Runtime(copied, writable=cid == "S10") as reader:
                        if cid != "S10":
                            reader.read_attempt(**target["input"])
                    raise AssertionError("corrupt/unknown input was accepted")
                except AppError as exc:
                    observations["error"] = exc.code
                    assert exc.code == case["expected"]["error"]
                assert sha((copied / "app.sqlite3").read_bytes()) == corrupt_sha
                assert sha((workspace / "app.sqlite3").read_bytes()) == pristine_sha
                observations.update(original_database_sha256=pristine_sha, corrupt_database_sha256=corrupt_sha,
                                    corrupt_copy_preserved=True, original_preserved=True, writes_retried=False)
        except Exception:
            failures.append(traceback.format_exc())
        finally:
            if peer:
                peer.finish()
            if reader_for_stub:
                reader_for_stub.close()
            for proc in processes:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill(); proc.wait(timeout=5)
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream:
                        stream.close()
            if observer:
                observations["observer_cleanup_exit"] = observer.wait(8000)
                observer.close()
    record = dict(case_id=case["case_id"], input_sha256=sha(path.read_bytes()), passed=not failures,
                  failures=failures, observations=observations, elapsed_ms=(time.monotonic_ns() - started) / 1e6,
                  model_calls=0, scope="disposable SQLite + actual process exits; no power loss/hardware durability claim")
    write(out / (case["case_id"] + ".json"), record)
    return {k: record[k] for k in ("case_id", "passed", "failures", "elapsed_ms")}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cases", nargs="*")
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    freeze = load(LAB / "input-freeze.json")
    for entry in freeze["files"]:
        raw = (LAB / entry["path"]).read_bytes()
        assert len(raw) == entry["bytes"] and sha(raw) == entry["sha256"]
    manifest, code_sha = source_manifest(); write(args.out / "code-snapshot.json", manifest)
    results = []
    for path in sorted((LAB / "fixtures/state").glob("*.json")):
        if args.cases and path.stem.upper() not in args.cases:
            continue
        record = run_case(path, args.out); results.append(record)
        print(record["case_id"], "PASS" if record["passed"] else "FAIL", flush=True)
    report = dict(passed=bool(results) and all(r["passed"] for r in results), cases=results, cases_executed=len(results),
                  code_snapshot_digest=code_sha, frozen_files_verified=147, model_calls=0,
                  S08_observer_platform="Windows read/wait handle opened while actor and child live, no termination access",
                  power_loss_or_disk_hardware_test=False)
    write(args.out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
