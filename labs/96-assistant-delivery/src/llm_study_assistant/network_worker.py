"""One owned HTTP exchange. No SQLite, workspace, model keys or grandchildren."""

import base64
import http.client
import os
import socket
import sys
import time

from .jsonio import AppError, require
from .transport_protocol import BODY_CAP, content_error, decode64, encoded_frame, extension_limits, framing, headers_shape, read_frame


def main():
    start = read_frame(sys.stdin.buffer, cap=extension_limits()["worker_start_frame_bytes"])
    fields = {"version", "nonce", "seq", "type", "role", "path", "port", "body_base64", "remaining_ms", "body_cap"}
    require(set(start) == fields and start["version"] == 1 and start["seq"] == 1 and start["type"] == "start", "worker_protocol")
    require(isinstance(start["nonce"], str) and 16 <= len(start["nonce"]) <= 80, "worker_protocol")
    require(start["role"] in ("tokenize", "generate"), "worker_protocol")
    require(start["path"] == ("/tokenize" if start["role"] == "tokenize" else "/v1/chat/completions"), "worker_protocol")
    require(type(start["port"]) is int and 1 <= start["port"] <= 65535 and
            type(start["remaining_ms"]) is int and 0 < start["remaining_ms"] <= 180000 and
            start["body_cap"] == BODY_CAP, "worker_protocol")
    body = decode64(start["body_base64"], 32768)
    deadline = time.monotonic() + start["remaining_ms"] / 1000
    seq = 0

    def send(kind, **fields):
        nonlocal seq
        seq += 1
        sys.stdout.buffer.write(encoded_frame(dict(version=1, nonce=start["nonce"], seq=seq, type=kind, **fields)))
        sys.stdout.buffer.flush()

    def remaining():
        value = min(10.0, deadline - time.monotonic())
        require(value > 0, "backend_outcome_unknown")
        return value

    send("ready", pid=os.getpid(), executable=sys.executable, prefix=sys.prefix)
    connection = http.client.HTTPConnection("127.0.0.1", start["port"], timeout=remaining())
    sent = False
    accepted = 0

    def piece(raw):
        nonlocal accepted
        remaining_bytes = BODY_CAP - accepted
        taken = raw[:remaining_bytes]
        if taken:
            send("body", base64=base64.b64encode(taken).decode("ascii"))
            accepted += len(taken)
        require(len(taken) == len(raw), "backend_body_limit")

    try:
        connection.connect()
        send("connected")
        grant = read_frame(sys.stdin.buffer)
        require(grant == dict(version=1, nonce=start["nonce"], seq=2, type="grant_send"), "worker_protocol")
        connection.sock.settimeout(remaining())
        sent = True
        # bytes prevent http.client's str/ISO-8859-1 encoding path. It has no
        # proxy or redirect handling and this worker never retries.
        connection.request("POST", start["path"], body=body,
                           headers={"Content-Type": "application/json; charset=utf-8", "Connection": "close"})
        response = connection.getresponse()
        headers = headers_shape([[name, value] for name, value in response.getheaders()])
        require(100 <= response.status <= 599, "backend_headers")
        send("headers", status=response.status, headers=headers)
        boundary, announced = framing(headers)
        require(announced is None or announced <= BODY_CAP, "backend_body_limit")
        if response.status == 200:
            error = content_error(headers)
            require(error is None, error or "backend_headers")
        while True:
            remaining()
            try:
                raw = response.read1(4096)
            except http.client.IncompleteRead as exc:
                if exc.partial:
                    piece(exc.partial)
                raise AppError("backend_incomplete") from exc
            if not raw:
                break
            piece(raw)
        require(announced is None or accepted == announced, "backend_incomplete")
        send("end", entity_bytes=accepted, framing_complete=True)
    except AppError as exc:
        send("error", code=exc.code)
    except (socket.timeout, TimeoutError, OSError, http.client.HTTPException):
        send("error", code="backend_outcome_unknown" if sent else "connect_failed")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AppError, BrokenPipeError):
        # Parent may be gone. Never turn diagnostic prose into a valid frame.
        raise SystemExit(2)
