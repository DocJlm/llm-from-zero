"""Parent-owned, bounded pipe supervision; no trust in historical PIDs."""

import base64
import io
import os
import queue
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path

from .jsonio import AppError, loads, require, sha
from .resources import validate
from .transport_protocol import BODY_CAP, FRAME_CAP, content_error, decode64, encoded_frame, extension_limits, framing, headers_shape


ERROR_CODES = {"connect_failed", "backend_outcome_unknown", "backend_incomplete", "backend_body_limit",
               "backend_headers", "backend_encoding", "backend_content_type", "worker_protocol"}


def path_identity(value):
    return os.path.normcase(os.path.abspath(value))


class NetworkClient:
    def __init__(self, *, worker_args=None):
        # Only trusted Python code may replace this for a controlled test peer.
        # No CLI request, profile field or HTTP input supplies process arguments.
        self.worker_args = worker_args or ["-m", "llm_study_assistant.network_worker"]
        self.cleanup_unknown = False
        self.last_result = None

    def exchange(self, role, profile, body, deadline_ns, *, checkpoint,
                 before_grant, on_update=lambda result, phase: None):
        require(not self.cleanup_unknown, "worker_cleanup_unknown")
        validate(profile, "GenerationProfile", "backend_contract")
        require(role in ("tokenize", "generate") and profile["host"] == "127.0.0.1", "backend_contract")
        checkpoint()
        nonce = secrets.token_hex(24)
        remaining_ms = max(1, min(180000, (deadline_ns - time.monotonic_ns()) // 1000000))
        start = dict(version=1, nonce=nonce, seq=1, type="start", role=role,
                     path="/tokenize" if role == "tokenize" else "/v1/chat/completions",
                     port=int(profile["port"]), body_base64=base64.b64encode(body).decode("ascii"),
                     remaining_ms=remaining_ms, body_cap=BODY_CAP)
        # The v3 capacity addendum expands only this parent-to-child start
        # frame; child stdout still uses FRAME_CAP and bounded body pieces.
        try:
            initial = encoded_frame(start, cap=extension_limits()["worker_start_frame_bytes"])
        except AppError as exc:
            raise AppError("input_budget", "请求超过当前worker起始帧容量。") from exc
        env = os.environ.copy()
        executable = sys.executable
        flags = 0
        if os.name == "nt":
            executable = getattr(sys, "_base_executable", sys.executable)
            env["__PYVENV_LAUNCHER__"] = sys.executable
            flags = subprocess.CREATE_NO_WINDOW
        # Resolve -m from the same package tree that the parent has loaded, not
        # from a reader's working directory containing a same-named module.
        launch_cwd = str(Path(__file__).resolve().parent.parent)
        process = subprocess.Popen([executable, "-X", "utf8", "-B", *self.worker_args],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   bufsize=0, env=env, creationflags=flags, close_fds=True, cwd=launch_cwd)
        inbox = queue.Queue(maxsize=64)
        outgoing = queue.Queue(maxsize=2)
        stopping = threading.Event()
        result = dict(role=role, body=b"", headers=None, headers_complete=False, status=None,
                      complete=False, granted=False, error=None,
                      worker=dict(pid=process.pid, expected_executable=sys.executable, expected_prefix=sys.prefix, launch_cwd=launch_cwd,
                                  ready=None, exit_code=None, exit_confirmed=False, terminate_requested=False,
                                  kill_requested=False, stdout_bytes=0, stderr_bytes=0, stderr_base64="",
                                  frames=0, trace=[], grant_ns=None, error_frame_base64=None))
        self.last_result = result
        worker = result["worker"]

        def emit(item):
            while not stopping.is_set():
                try:
                    inbox.put(item, timeout=.05)
                    return
                except queue.Full:
                    pass

        def stdout_reader():
            total = 0
            stream = io.BufferedReader(process.stdout, buffer_size=8192)
            try:
                while not stopping.is_set():
                    line = stream.readline(FRAME_CAP + 1)
                    when = time.monotonic_ns()
                    if not line:
                        emit(("stdout_eof", None, when))
                        return
                    total += len(line)
                    if len(line) > FRAME_CAP or not line.endswith(b"\n") or total > 3145728:
                        emit(("pipe_fault", line[:FRAME_CAP], when))
                        return
                    emit(("line", line, when))
            except (OSError, ValueError):
                emit(("pipe_fault", b"", time.monotonic_ns()))
            finally:
                stream.close()

        def stderr_reader():
            total = 0
            try:
                while not stopping.is_set():
                    piece = process.stderr.read(4096)
                    when = time.monotonic_ns()
                    if not piece:
                        emit(("stderr_eof", None, when))
                        return
                    total += len(piece)
                    emit(("stderr", piece, when))
                    if total > 65536:
                        return
            except (OSError, ValueError):
                emit(("pipe_fault", b"", time.monotonic_ns()))
            finally:
                process.stderr.close()

        def stdin_writer():
            try:
                while not stopping.is_set():
                    try:
                        message = outgoing.get(timeout=.05)
                    except queue.Empty:
                        continue
                    view = memoryview(message)
                    while view:
                        count = process.stdin.write(view)
                        if not count:
                            raise BrokenPipeError()
                        view = view[count:]
                    process.stdin.flush()
                    if message != initial:
                        return
            except (OSError, ValueError):
                emit(("write_fault", b"", time.monotonic_ns()))
            finally:
                process.stdin.close()

        threads = [threading.Thread(target=fn, daemon=True) for fn in (stdout_reader, stderr_reader, stdin_writer)]
        for thread in threads:
            thread.start()
        outgoing.put_nowait(initial)
        seq = 0
        phase = "starting"
        terminal = False
        stdout_done = stderr_done = False
        stderr = bytearray()
        fatal = None
        try:
            while True:
                checkpoint()
                require(time.monotonic_ns() < deadline_ns, "deadline")
                if stdout_done and stderr_done and process.poll() is not None and inbox.empty():
                    break
                try:
                    kind, payload, when = inbox.get(timeout=.05)
                except queue.Empty:
                    continue
                if kind == "stdout_eof":
                    stdout_done = True
                    continue
                if kind == "stderr_eof":
                    stderr_done = True
                    continue
                if kind == "stderr":
                    worker["stderr_bytes"] += len(payload)
                    stderr.extend(payload[:max(0, 65536 - len(stderr))])
                    require(worker["stderr_bytes"] <= 65536, "worker_protocol")
                    continue
                if kind in ("pipe_fault", "write_fault"):
                    worker["error_frame_base64"] = base64.b64encode(payload).decode("ascii")
                    raise AppError("worker_protocol")
                worker["stdout_bytes"] += len(payload)
                worker["frames"] += 1
                require(worker["frames"] <= 4096 and worker["stdout_bytes"] <= 3145728, "worker_protocol")
                worker["error_frame_base64"] = base64.b64encode(payload).decode("ascii")
                try:
                    frame = loads(payload, cap=FRAME_CAP)
                except AppError as exc:
                    raise AppError("worker_protocol") from exc
                require(isinstance(frame, dict) and frame.get("version") == 1 and
                        type(frame.get("version")) is int and frame.get("nonce") == nonce and
                        type(frame.get("seq")) is int and frame["seq"] == seq + 1 and not terminal,
                        "worker_protocol")
                seq += 1
                typ = frame.get("type")
                extra = set(frame) - {"version", "nonce", "seq", "type"}
                worker["trace"].append(dict(seq=seq, type=typ, received_ns=when, frame_sha256=sha(payload)))
                if typ == "ready":
                    require(phase == "starting" and extra == {"pid", "executable", "prefix"}, "worker_protocol")
                    require(type(frame["pid"]) is int and frame["pid"] == process.pid and
                            isinstance(frame["executable"], str) and isinstance(frame["prefix"], str) and
                            path_identity(frame["executable"]) == path_identity(sys.executable) and
                            path_identity(frame["prefix"]) == path_identity(sys.prefix), "worker_protocol")
                    worker["ready"] = {k: frame[k] for k in ("pid", "executable", "prefix")}
                    phase = "ready"
                elif typ == "connected":
                    require(phase == "ready" and not extra, "worker_protocol")
                    checkpoint()
                    # This callback durably records the request/send intent.
                    before_grant(result)
                    checkpoint()
                    worker["grant_ns"] = time.monotonic_ns()
                    result["granted"] = True
                    outgoing.put_nowait(encoded_frame(dict(version=1, nonce=nonce, seq=2, type="grant_send")))
                    phase = "granted"
                elif typ == "headers":
                    require(phase == "granted" and extra == {"status", "headers"} and
                            when >= worker["grant_ns"] and type(frame["status"]) is int and
                            100 <= frame["status"] <= 599, "worker_protocol")
                    result.update(headers=headers_shape(frame["headers"]), headers_complete=True, status=frame["status"])
                    on_update(result, "headers")
                    boundary, announced = framing(result["headers"])
                    require(announced is None or announced <= BODY_CAP, "backend_body_limit")
                    if result["status"] == 200:
                        error = content_error(result["headers"])
                        require(error is None, error or "backend_headers")
                    phase = "body"
                elif typ == "body":
                    require(phase == "body" and extra == {"base64"}, "worker_protocol")
                    raw = decode64(frame["base64"], 4096)
                    require(bool(raw) and len(result["body"]) + len(raw) <= BODY_CAP, "worker_protocol")
                    result["body"] += raw
                    on_update(result, "body")
                elif typ == "end":
                    require(phase == "body" and extra == {"entity_bytes", "framing_complete"} and
                            type(frame["entity_bytes"]) is int and frame["entity_bytes"] == len(result["body"]) and
                            frame["framing_complete"] is True, "worker_protocol")
                    _, announced = framing(result["headers"])
                    require(announced is None or announced == len(result["body"]), "backend_incomplete")
                    terminal = True
                    phase = "end"
                elif typ == "error":
                    require(phase in ("ready", "granted", "body") and extra == {"code"} and
                            frame["code"] in ERROR_CODES, "worker_protocol")
                    require(frame["code"] != "connect_failed" or phase == "ready", "worker_protocol")
                    result["error"] = frame["code"]
                    terminal = True
                    phase = "error"
                else:
                    raise AppError("worker_protocol")
                worker["error_frame_base64"] = None
            require(terminal and process.returncode == 0, "worker_protocol")
            result["complete"] = phase == "end"
        except AppError as exc:
            result["error"] = exc.code
        except BaseException as exc:
            fatal = exc
        finally:
            # Only the handle we created is eligible for termination. Waiting is
            # bounded and confirmed; a timeout alone is not an exit certificate.
            stopping.set()
            if process.poll() is None:
                worker["terminate_requested"] = True
                try:
                    process.terminate()
                except OSError:
                    pass
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    worker["kill_requested"] = True
                    try:
                        process.kill()
                    except OSError:
                        pass
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.cleanup_unknown = True
            worker["exit_code"] = process.poll()
            worker["exit_confirmed"] = worker["exit_code"] is not None
            if not worker["exit_confirmed"]:
                self.cleanup_unknown = True
                result.update(error="worker_cleanup_unknown", complete=False)
            for thread in threads:
                thread.join(timeout=.25)
            worker["reader_threads_finished"] = all(not t.is_alive() for t in threads)
            worker["stderr_base64"] = base64.b64encode(stderr).decode("ascii")
            worker["stderr_sha256"] = sha(bytes(stderr))
            if result["error"]:
                result["complete"] = False
            if fatal is None:
                on_update(result, "finished")
        if fatal is not None:
            raise fatal
        return result
