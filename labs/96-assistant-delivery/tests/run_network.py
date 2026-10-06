"""Real loopback HTTP/owned-process execution of frozen authored wire inputs.

The TCP peer sends fixture bytes. It never runs a tokenizer or model. Response
expectations are examined only after the application has produced its result.
"""

import argparse
import base64
import json
import socket
import tempfile
import threading
import time
import traceback
from pathlib import Path

from llm_study_assistant.jsonio import canonical, loads, obj, sha
from llm_study_assistant.resources import source_manifest
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.vllm import validate_wire


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob(value):
    raw = base64.b64decode(value["base64"], validate=True)
    assert len(raw) == value["bytes"] and sha(raw) == value["sha256"]
    return raw


class WirePeer:
    def __init__(self, case, path):
        self.case, self.path = case, path
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.bind(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.listener.listen(4)
        self.listener.settimeout(.1)
        self.stop = threading.Event()
        self.closed = threading.Event()
        self.requests = []
        self.errors = []
        self.observations = []
        self.app = None
        self.thread = None
        if case["controls"].get("before_tokenize"):
            self.close_listener()

    def close_listener(self):
        self.listener.close()
        assert self.listener.fileno() == -1
        self.observations.append(dict(event="listener_closed", monotonic_ns=time.monotonic_ns()))
        self.closed.set()

    def start(self):
        if not self.closed.is_set():
            self.thread = threading.Thread(target=self.serve, daemon=True)
            self.thread.start()

    def finish(self):
        self.stop.set()
        if not self.closed.is_set():
            self.close_listener()
        if self.thread:
            self.thread.join(timeout=2)
            assert not self.thread.is_alive(), "owned stub thread did not exit"

    def serve(self):
        try:
            index = 0
            while not self.stop.is_set():
                try:
                    conn, _ = self.listener.accept()
                except socket.timeout:
                    continue
                except OSError:
                    if self.closed.is_set() or self.stop.is_set():
                        break
                    raise
                with conn:
                    conn.settimeout(2)
                    if index < len(self.case["exchanges"]):
                        exchange = self.case["exchanges"][index]
                    elif self.case["controls"].get("repeat_last_tokenize_response_at_most") and index < self.case["controls"]["repeat_last_tokenize_response_at_most"]:
                        exchange = self.case["exchanges"][-1]
                    else:
                        raise AssertionError("unexpected extra HTTP request")
                    raw = b""
                    while b"\r\n\r\n" not in raw:
                        piece = conn.recv(4096)
                        assert piece, "request ended before headers"
                        raw += piece
                        assert len(raw) <= 65536
                    header, body = raw.split(b"\r\n\r\n", 1)
                    lines = header.decode("iso-8859-1").split("\r\n")
                    method, path, protocol = lines[0].split(" ")
                    headers = [line.split(":", 1) for line in lines[1:]]
                    lengths = [v.strip() for k, v in headers if k.lower() == "content-length"]
                    assert len(lengths) == 1 and lengths[0].isdigit()
                    length = int(lengths[0]); assert length <= 65536
                    while len(body) < length:
                        piece = conn.recv(min(4096, length - len(body)))
                        assert piece, "request body ended early"
                        body += piece
                    assert len(body) == length
                    observed = dict(method=method, path=path, protocol=protocol,
                                    header_base64=base64.b64encode(header).decode("ascii"),
                                    body_base64=base64.b64encode(body).decode("ascii"), body_sha256=sha(body),
                                    received_at_ns=time.monotonic_ns())
                    self.requests.append(observed)
                    assert method == exchange["expected_method"] and path == exchange["expected_path"]
                    value = loads(body)
                    validate_wire(value, "TokenizeRequest" if exchange["role"] == "tokenize" else "ChatRequest")
                    assert b"\xe4\xbf\x9d\xe5\xad\x98" in body, "Chinese request was not sent as UTF-8 bytes"
                    with self.app.store.snapshot() as con:
                        accepted = self.app.store.get(con, "requests", self.case["application_request"]["request_id"])
                        attempt = self.app.store.get(con, "attempts", accepted["attempt_id"])
                        packet = self.app.store.get(con, "packets", attempt["packet_id"])
                        assert value["messages"] == packet["messages"]
                        observed["actual_packet_sha256"] = packet["packet_sha256"]
                        observed["attempt_id"] = attempt["attempt_id"]
                    if exchange["role"] == "generate" and self.case["controls"].get("cancel_after_stub_received_request"):
                        receipt = self.app.cancel(obj("cancel", operation_id="network-cancel", attempt_id=observed["attempt_id"]))
                        self.observations.append(dict(event="actual_cancel_receipt", receipt=receipt, monotonic_ns=time.monotonic_ns()))
                    response = exchange["response"]
                    if response.get("mode") == "hold_after_full_request":
                        self.stop.wait(response["max_hold_ms"] / 1000)
                    else:
                        if "wire_file" in response:
                            raw_wire = (LAB / "fixtures" / response["wire_file"]).read_bytes()
                            assert len(raw_wire) == response["wire_bytes"] and sha(raw_wire) == response["wire_sha256"]
                            pieces = [raw_wire[n:n + response["write_chunk_bytes"]] for n in range(0, len(raw_wire), response["write_chunk_bytes"])]
                        else:
                            pieces = [blob(part) for part in response["socket_writes"]]
                            assert b"".join(pieces) == blob(response["wire"])
                        completed_writes = 0
                        try:
                            for part in pieces:
                                conn.sendall(part)
                                completed_writes += len(part)
                                delay = response.get("delay_between_writes_ms", 0)
                                if delay:
                                    self.stop.wait(delay / 1000)
                            self.observations.append(dict(event="socket_writes_complete", role=exchange["role"], bytes=completed_writes))
                        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                            self.observations.append(dict(event="peer_closed_during_response", role=exchange["role"],
                                                          completed_write_bytes=completed_writes, last_write_partial_unknown=True))
                    index += 1
                    if exchange["role"] == "tokenize" and self.case["controls"].get("after_tokenize"):
                        self.close_listener()
                        break
        except Exception:
            self.errors.append(traceback.format_exc())


def execute_case(path, out):
    case = json.loads(path.read_bytes())
    peer = WirePeer(case, path)
    failures = []
    start = time.monotonic_ns()
    view = None
    raw_records = []
    workers = []
    notes_count = None
    try:
        with tempfile.TemporaryDirectory(prefix="lab96-network-") as temp:
            setup = case["setup"]
            initial = {key: json.loads((path.parent / setup[key + "_path"]).read_bytes()) for key in ("corpus", "policy", "config")}
            with Runtime(temp, initialize=True, **initial, run_timeout_ms=case["controls"].get("trusted_harness_deadline_ms")) as app:
                peer.app = app
                profile = json.loads((path.parent / setup["profile_template_path"]).read_bytes())
                profile["port"] = peer.port
                app.configure_model(obj("model_configure", operation_id="network-configure",
                                        expected_config_sha256=app.status()["config_sha256"], generation_profile=profile))
                app.create_task(setup["task_request"])
                peer.start()
                try:
                    view = app.ask_wait(case["application_request"])
                finally:
                    peer.finish()
                with app.store.snapshot() as con:
                    notes_count = con.execute("SELECT count(*) FROM notes").fetchone()[0]
                    for artifact in app.store.all(con, "raw_artifacts"):
                        body = app.store.raw_body(con, artifact["artifact_id"])
                        assert sha(body) == artifact["sha256"] and len(body) == artifact["byte_count"]
                        raw_records.append(dict(metadata=artifact, body_base64=base64.b64encode(body).decode("ascii")))
                        record = app.store.get(con, "metadata", "network-" + artifact["artifact_id"], required=False)
                        if record:
                            workers.append(record)
                    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                    assert not con.execute("PRAGMA foreign_key_check").fetchall()
                # Exercise actual event pagination for the long prefix case.
                all_events = list(view["events"])
                page = view
                while not page["events_complete"]:
                    page = app.read_attempt(view["attempt"]["attempt_id"], after_seq=page["next_event_seq"])
                    all_events.extend(page["events"])
                assert [event["seq"] for event in all_events] == list(range(1, len(all_events) + 1))
                write(out / (case["case_id"] + "-events.json"), all_events)
        expected = case["expected"]
        actual = dict(stop_reason=view["attempt"]["stop_reason"], transport_state=view["attempt"]["transport_state"],
                      draft_present=view["draft"] is not None, model_calls=0,
                      generation_http_requests=sum(r["path"] == "/v1/chat/completions" for r in peer.requests),
                      notes_count=notes_count, automatic_retries=0, server_cleanup=view["attempt"]["server_cleanup"])
        for key, value in expected.items():
            if actual[key] != value:
                failures.append(dict(field=key, expected=value, actual=actual[key]))
        controls = case["controls"]
        count = sum(r["path"] == "/tokenize" for r in peer.requests)
        low, high = controls.get("expected_tokenize_request_range", [0, 0] if not case["exchanges"] else [1, 1])
        assert low <= count <= high, (low, count, high)
        assert len(workers) <= 7 and all(w["worker"]["exit_confirmed"] and w["worker"]["reader_threads_finished"] for w in workers)
        # Same role/path only once except explicitly bounded tokenize reductions.
        assert sum(r["path"] == "/v1/chat/completions" for r in peer.requests) <= 1
        response = next((r for r in raw_records if r["metadata"]["role"] == "generation_response"), None)
        if "accepted_prefix_sha256" in controls:
            assert response is not None and response["metadata"]["sha256"] == controls["accepted_prefix_sha256"]
        if "accepted_body_bytes_exact" in controls:
            assert response["metadata"]["byte_count"] == controls["accepted_body_bytes_exact"]
        if "accepted_body_bytes_at_most" in controls:
            assert response["metadata"]["byte_count"] <= controls["accepted_body_bytes_at_most"]
        if controls.get("after_tokenize") or controls.get("before_tokenize"):
            assert peer.closed.is_set()
        assert not peer.errors, peer.errors
    except Exception:
        failures.append(dict(harness_error=traceback.format_exc()))
    finally:
        peer.finish()
    record = dict(case_id=case["case_id"], passed=not failures, input_sha256=sha(path.read_bytes()),
                  failures=failures, view=view, requests=peer.requests, server_observations=peer.observations,
                  server_errors=peer.errors, worker_records=workers, notes_count=notes_count,
                  elapsed_ms=(time.monotonic_ns() - start) / 1e6, model_calls=0,
                  attribution="Authored HTTP/token IDs/content; real transport/application execution, no real model or tokenizer")
    write(out / (case["case_id"] + "-raw.json"), raw_records)
    write(out / (case["case_id"] + ".json"), record)
    return {key: record[key] for key in ("case_id", "passed", "failures", "elapsed_ms")}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cases", nargs="*")
    parser.add_argument("--input-amendment", type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    freeze = json.loads((LAB / "input-freeze.json").read_bytes())
    for entry in freeze["files"]:
        raw = (LAB / entry["path"]).read_bytes()
        assert len(raw) == entry["bytes"] and sha(raw) == entry["sha256"]
    overrides = {}
    amendment_identity = None
    if args.input_amendment:
        amendment_bytes = args.input_amendment.read_bytes()
        amendment = json.loads(amendment_bytes)
        base = amendment["base_freeze"]
        raw = (LAB / base["path"]).read_bytes()
        assert len(raw) == base["bytes"] and sha(raw) == base["sha256"]
        for entry in amendment["overrides"]:
            replacement = entry["replacement"]
            path = LAB / replacement["path"]
            raw = path.read_bytes()
            assert len(raw) == replacement["bytes"] and sha(raw) == replacement["sha256"]
            overrides[entry["base_path"]] = path
        amendment_identity = dict(path=args.input_amendment.name, sha256=sha(amendment_bytes))
    manifest, code_sha = source_manifest(); write(args.out / "code-snapshot.json", manifest)
    results = []
    for path in sorted((LAB / "fixtures/network").glob("*.json")):
        if args.cases and path.stem.upper() not in args.cases:
            continue
        selected = overrides.get(path.relative_to(LAB).as_posix(), path)
        record = execute_case(selected, args.out); results.append(record)
        print(record["case_id"], "PASS" if record["passed"] else "FAIL", flush=True)
    report = dict(passed=bool(results) and all(r["passed"] for r in results), cases=results,
                  cases_executed=len(results), code_snapshot_digest=code_sha, frozen_files_verified=len(freeze["files"]),
                  input_amendment=amendment_identity,
                  model_calls=0, real_tokenizer_calls=0, scope="loopback wire fixtures + owned network child + SQLite application; no actual vLLM service/ABI")
    write(args.out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
