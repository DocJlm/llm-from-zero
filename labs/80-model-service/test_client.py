"""Artificial protocol fixtures only. No network, model or timing benchmark."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from client import ChatStream, ProtocolError, nonstream_result, run, sse_events


def event(content=None, finish=None, *, role=None, usage=None, empty=False):
    delta = {"content": content}
    if role:
        delta["role"] = role
    item = {"id": "chatcmpl-artificial-fixture", "model": "fixture-only", "choices": []}
    if not empty:
        item["choices"] = [{"index": 0, "delta": delta, "finish_reason": finish}]
    if usage is not None:
        item["usage"] = usage
    return ("data: " + json.dumps(item, ensure_ascii=False) + "\n\n").encode("utf-8")


# These words and counts are authored test data, never model output or telemetry.
USAGE = {"prompt_tokens": 9, "completion_tokens": 3, "total_tokens": 12}
STREAM = (b": fixture keep-alive\n\n" + event("", role="assistant")
          + event("这是") + event("人工样例。", "stop")
          + event(usage=USAGE, empty=True) + b"data: [DONE]\n\n")


def parsed(chunks):
    result = ChatStream()
    for name, data in sse_events(chunks):
        result.accept(name, data)
    return result


class FakeResponse:
    status = 200
    length = None

    def __init__(self, body):
        self.body = io.BytesIO(body)
        self.closed = False

    def getheaders(self):
        return [("Content-Type", "text/event-stream")]

    def getheader(self, name, default=""):
        return "text/event-stream" if name == "Content-Type" else default

    def read1(self, n):
        return self.body.read(n)

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, response):
        self.response = response
        self.sent = []
        self.closed = False

    def request(self, *args, **kwargs):
        self.sent.append((args, kwargs))

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


class ClientTests(unittest.TestCase):
    def test_utf8_arbitrary_cuts_and_final_delta(self):
        whole = parsed([STREAM])
        split = parsed([STREAM[i:i + 1] for i in range(len(STREAM))])
        self.assertEqual(whole.record(), split.record())
        self.assertEqual(split.text, "这是人工样例。")
        self.assertEqual(split.content_events, 2)
        self.assertEqual(split.usage, USAGE)
        self.assertEqual(split.status(), "completed_stop")

    def test_sse_lines_bom_empty_multiline_and_eof(self):
        wire = b"\xef\xbb\xbf: comment\r\nid: x\rretry: 3\r\nevent: message\rdata: a\rdata:  b\r\ndata\r\n\r\ndata: unfinished"
        self.assertEqual(list(sse_events([wire[:2], wire[2:]])), [("message", "a\n b\n")])
        self.assertEqual(list(sse_events([b"data\n\n"])), [("message", "")])

    def test_done_does_not_prove_success(self):
        self.assertEqual(parsed([b"data: [DONE]\n\n"]).status(), "incomplete")
        no_blank = event("片段", "stop") + b"data: [DONE]\n"
        self.assertEqual(parsed([no_blank]).status(), "incomplete")
        error = b'data: {"error":{"message":"artificial error","type":"test","code":500}}\n\n'
        result = parsed([event("片段"), error, b"data: [DONE]\n\n"])
        self.assertEqual(result.status(), "server_error")
        self.assertTrue(result.done)
        self.assertEqual(result.text, "片段")

    def test_invalid_bytes_json_identity_and_limit(self):
        with self.assertRaises(UnicodeDecodeError):
            list(sse_events([b"data: \xff\n\n"]))
        with self.assertRaises(json.JSONDecodeError):
            parsed([b"data: {\n\n"])
        with self.assertRaises(ProtocolError):
            list(sse_events([b"data: x\n\n"], max_bytes=3))
        with self.assertRaises(ProtocolError):
            parsed([event("x"), event("y").replace(b"fixture-only", b"different")])

    def test_nonstream_length_and_error(self):
        item = {"id": "artificial", "model": "fixture-only", "choices": [
            {"index": 0, "message": {"content": "人工片段"}, "finish_reason": "length"}], "usage": USAGE}
        self.assertEqual(nonstream_result(json.dumps(item))["status"], "completed_length")
        self.assertEqual(nonstream_result('{"error":{"code":400}}')["status"], "server_error")
        for field in ("id", "model"):
            missing = dict(item)
            del missing[field]
            with self.assertRaises(ProtocolError):
                nonstream_result(json.dumps(missing))
        with self.assertRaises(ProtocolError):
            nonstream_result(json.dumps(dict(item, usage="not-an-object")))
        with self.assertRaises(ProtocolError):
            nonstream_result('{"error":null}')

    def test_choice_and_count_are_integers(self):
        for value in (False, 0.0):
            with self.assertRaises(ProtocolError):
                parsed([event("x").replace(b'"index": 0', b'"index": ' + json.dumps(value).encode())])
            with self.assertRaises(ProtocolError):
                nonstream_result(json.dumps({"id": "x", "model": "fixture-only", "choices": [
                    {"index": value, "message": {"content": "x"}, "finish_reason": "stop"}]}))
        for n in (True, 1.0):
            with self.assertRaises(ValueError):
                run({"n": n}, None)

    def test_local_stop_preserves_prefix_and_closes_no_retry(self):
        response = FakeResponse(STREAM)
        connection = FakeConnection(response)
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "one"
            with patch("client.http.client.HTTPConnection", return_value=connection):
                code = run({"n": 1, "stream": True}, out, stop_after_content_events=1)
            record = json.loads((out / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 1)
            self.assertEqual(record["status"], "client_stopped")
            self.assertEqual(record["text"], "这是")
            self.assertFalse(record["server_cleanup_observed"])
            self.assertEqual(len(connection.sent), 1)
            self.assertEqual((out / "response.body").read_bytes(), STREAM)
            self.assertTrue(response.closed and connection.closed)
            with self.assertRaises(FileExistsError):
                run({"n": 1, "stream": True}, out)
            self.assertEqual(len(connection.sent), 1)

    def test_stream_parse_failure_still_records_and_closes(self):
        response = FakeResponse(event("保留片段") + b"data: invalid JSON\n\n")
        connection = FakeConnection(response)
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "bad"
            with patch("client.http.client.HTTPConnection", return_value=connection):
                code = run({"stream": True}, out)
            record = json.loads((out / "result.json").read_text(encoding="utf-8"))
            self.assertEqual((code, record["status"]), (1, "client_error"))
            self.assertEqual(record["text"], "保留片段")
            self.assertEqual(record["error_type"], "JSONDecodeError")
            self.assertTrue(response.closed and connection.closed)
            self.assertEqual(len(connection.sent), 1)


if __name__ == "__main__":
    unittest.main()
