"""One local text Chat request; preserve bytes and distinguish partial output.

Python 3.12 standard library. No retry, reconnect, model import or download.
The SSE reader implements the data/event subset needed by this lab.
"""

import argparse
import codecs
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
from pathlib import Path
import time
import uuid

MAX_BYTES = 1024 * 1024


class ProtocolError(ValueError):
    pass


def sse_events(chunks, max_bytes=MAX_BYTES):
    """Yield (event type, data) after a blank line, across arbitrary byte cuts.

    This JSON client rejects invalid UTF-8. It does not implement EventSource
    reconnection, id persistence, or retry. EOF never dispatches pending data.
    """
    decoder = codecs.getincrementaldecoder("utf-8-sig")("strict")
    line, data, event = [], [], "message"
    after_cr = False
    received = 0

    def characters():
        nonlocal received
        for chunk in chunks:
            received += len(chunk)
            if received > max_bytes:
                raise ProtocolError("response body exceeds byte limit")
            yield from decoder.decode(chunk)
        yield from decoder.decode(b"", final=True)

    for char in characters():
        if after_cr:
            after_cr = False
            if char == "\n":
                continue
        if char not in "\r\n":
            line.append(char)
            continue
        after_cr = char == "\r"
        value = "".join(line)
        line.clear()
        if not value:
            if data:
                yield event or "message", "\n".join(data)
            data, event = [], "message"
        elif not value.startswith(":"):
            field, colon, value = value.partition(":")
            if colon and value.startswith(" "):
                value = value[1:]
            if field == "data":
                data.append(value)
            elif field == "event":
                event = value


class ChatStream:
    def __init__(self):
        self.text = ""
        self.response_id = None
        self.model = None
        self.finish_reason = None
        self.usage = None
        self.done = False
        self.error = None
        self.content_events = 0

    def accept(self, event, data):
        if self.done:
            raise ProtocolError("data after DONE")
        if event != "message":
            raise ProtocolError("unexpected named SSE event")
        if data == "[DONE]":
            self.done = True
            return ""
        item = json.loads(data)
        if not isinstance(item, dict):
            raise ProtocolError("Chat event must be a JSON object")
        if "error" in item:
            if not isinstance(item["error"], dict):
                raise ProtocolError("invalid error envelope")
            self.error = item["error"]
            return ""
        for field, attr in (("id", "response_id"), ("model", "model")):
            value = item.get(field)
            if not isinstance(value, str) or not value:
                raise ProtocolError("missing response identity: " + field)
            previous = getattr(self, attr)
            if previous is not None and previous != value:
                raise ProtocolError("response identity changed: " + field)
            setattr(self, attr, value)
        usage = item.get("usage")
        if usage is not None:
            if not isinstance(usage, dict):
                raise ProtocolError("usage must be an object or null")
            self.usage = usage
        choices = item.get("choices")
        if not isinstance(choices, list):
            raise ProtocolError("choices must be a list")
        if not choices and usage is not None:
            return ""
        if len(choices) != 1 or not isinstance(choices[0], dict):
            raise ProtocolError("this lab requires one text choice")
        choice = choices[0]
        if type(choice.get("index")) is not int or choice["index"] != 0 or self.finish_reason is not None:
            raise ProtocolError("unexpected choice index or data after finish")
        delta = choice.get("delta")
        if not isinstance(delta, dict):
            raise ProtocolError("missing delta object")
        if delta.get("tool_calls") or delta.get("reasoning"):
            raise ProtocolError("this lab expects non-thinking text without tools")
        text = delta.get("content")
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise ProtocolError("content must be text or null")
        self.text += text
        self.content_events += bool(text)
        reason = choice.get("finish_reason")
        if reason is not None:
            if not isinstance(reason, str) or not reason:
                raise ProtocolError("invalid finish_reason")
            self.finish_reason = reason
        return text

    def status(self):
        if self.error is not None:
            return "server_error"
        if self.done and self.finish_reason in ("stop", "length"):
            return "completed_" + self.finish_reason
        return "incomplete"

    def record(self):
        return dict(vars(self), status=self.status(), missing_usage=self.usage is None)


def nonstream_result(body):
    item = json.loads(body)
    if not isinstance(item, dict):
        raise ProtocolError("response must be a JSON object")
    if "error" in item:
        if not isinstance(item["error"], dict):
            raise ProtocolError("invalid error envelope")
        return {"status": "server_error", "error": item["error"], "text": ""}
    for field in ("id", "model"):
        if not isinstance(item.get(field), str) or not item[field]:
            raise ProtocolError("missing response identity: " + field)
    if item.get("usage") is not None and not isinstance(item["usage"], dict):
        raise ProtocolError("usage must be an object or null")
    choices = item.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        raise ProtocolError("this lab requires one text choice")
    choice = choices[0]
    if not isinstance(choice, dict) or type(choice.get("index")) is not int or choice["index"] != 0:
        raise ProtocolError("unexpected choice index")
    message = choice.get("message")
    if not isinstance(message, dict) or message.get("tool_calls") or message.get("reasoning"):
        raise ProtocolError("this lab expects non-thinking text without tools")
    text = message.get("content")
    if not isinstance(text, str):
        raise ProtocolError("missing text content")
    reason = choice.get("finish_reason")
    return {"status": "completed_" + reason if reason in ("stop", "length") else "incomplete",
            "response_id": item.get("id"), "model": item.get("model"),
            "text": text, "finish_reason": reason, "usage": item.get("usage"),
            "missing_usage": item.get("usage") is None}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def body_chunks(response, raw):
    """Save a bounded prefix. Check the declared length when reading to EOF."""
    total = 0
    while True:
        chunk = response.read1(min(4096, MAX_BYTES - total + 1))
        if not chunk:
            if response.length not in (None, 0):
                raise ProtocolError("HTTP body ended before Content-Length")
            return
        raw.write(chunk[:MAX_BYTES - total])
        total += len(chunk)
        if total > MAX_BYTES:
            raise ProtocolError("response body exceeds byte limit; saved prefix only")
        yield chunk


def run(request, out, *, port=8000, timeout=30.0, stop_after_content_events=0):
    """Send exactly one request to loopback. Existing output directories fail."""
    if not isinstance(request, dict) or type(request.get("n", 1)) is not int or request.get("n", 1) != 1:
        raise ValueError("request must be a JSON object with n=1")
    if type(request.get("stream", False)) is not bool:
        raise ValueError("stream must be true or false")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite")
    if not 1 <= port <= 65535 or stop_after_content_events < 0:
        raise ValueError("invalid port or stop count")
    streaming = request.get("stream", False)
    if stop_after_content_events and not streaming:
        raise ValueError("active stop requires stream=true")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    body = json.dumps(request, ensure_ascii=False).encode("utf-8")
    (out / "request.json").write_bytes(body)
    request_id = uuid.uuid4().hex
    record = {"request_id_sent": request_id, "started_utc": datetime.now(timezone.utc).isoformat(),
              "address": f"http://127.0.0.1:{port}/v1/chat/completions",
              "socket_operation_timeout_seconds": timeout, "automatic_retries": 0,
              "body_limit_bytes": MAX_BYTES, "status": "not_completed", "text": ""}
    stream = ChatStream()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    response = None
    started = time.perf_counter()
    try:
        with (out / "response.body").open("wb") as raw:
            connection.request("POST", "/v1/chat/completions", body=body,
                               headers={"Content-Type": "application/json; charset=utf-8",
                                        "Accept": "text/event-stream" if streaming else "application/json",
                                        "X-Request-Id": request_id, "Connection": "close"})
            response = connection.getresponse()
            record["client_headers_seconds"] = time.perf_counter() - started
            record["http_status"] = response.status
            write_json(out / "response-headers.json", response.getheaders())

            chunks = body_chunks(response, raw)
            if response.status != 200:
                for _ in chunks:
                    pass
                record["status"] = "http_error"
            elif streaming:
                content_type = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
                if content_type != "text/event-stream":
                    for _ in chunks:
                        pass
                    raise ProtocolError("expected text/event-stream")
                # DONE ends Chat data. Keep reading for the HTTP end and reject extra events.
                for event, data in sse_events(chunks):
                    text = stream.accept(event, data)
                    if text:
                        record.setdefault("client_first_content_seconds", time.perf_counter() - started)
                        print(text, end="", flush=True)
                    if stop_after_content_events and stream.content_events >= stop_after_content_events:
                        record["status"] = "client_stopped"
                        break
                previous_status = record["status"]
                record.update(stream.record())
                if previous_status == "client_stopped":
                    record["status"] = previous_status
            else:
                received = b"".join(chunks)
                record.update(nonstream_result(received))
                print(record["text"], end="", flush=True)
    except KeyboardInterrupt:
        record.update(stream.record() if streaming else {})
        record["status"] = "client_interrupted"
    except (OSError, http.client.HTTPException, ValueError) as exc:
        record.update(stream.record() if streaming else {})
        record.update(status="client_error", error_type=type(exc).__name__, error=str(exc))
    finally:
        if response is not None:
            response.close()
        connection.close()
        record["client_elapsed_seconds"] = time.perf_counter() - started
        saved = (out / "response.body").read_bytes() if (out / "response.body").exists() else b""
        record["saved_body_bytes"] = len(saved)
        record["saved_body_sha256"] = hashlib.sha256(saved).hexdigest()
        record["server_cleanup_observed"] = False
        (out / "answer.txt").write_text(record["text"], encoding="utf-8")
        write_json(out / "result.json", record)
    print("\n" + record["status"])
    return 0 if record["status"] in ("completed_stop", "completed_length") else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--stream", action="store_true")
    parser.add_argument("--stop-after-content-events", type=int, default=0)
    args = parser.parse_args()
    request = json.loads(args.request.read_text(encoding="utf-8"))
    if args.stream:
        request.update(stream=True, stream_options={"include_usage": True})
    return run(request, args.out, port=args.port, timeout=args.timeout,
               stop_after_content_events=args.stop_after_content_events)


if __name__ == "__main__":
    raise SystemExit(main())
