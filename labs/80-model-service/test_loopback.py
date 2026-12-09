"""Local HTTP/1.1 exercises with authored bytes only. No model or public port."""
import contextlib
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from client import MAX_BYTES, run
from probe import probe
from test_client import STREAM


@contextlib.contextmanager
def fixture(replies):
    """Map (method, path) to (status, media type, bytes, framing)."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            key = self.command, self.path
            seen.append(key)
            if key not in replies:
                self.send_error(404)
                return
            status, media, body, framing = replies[key]
            self.send_response(status)
            self.send_header("Content-Type", media)
            self.send_header("Connection", "close")
            if framing in ("length", "short"):
                self.send_header("Content-Length", str(len(body) + int(framing == "short")))
            elif framing in ("chunked", "missing-zero"):
                self.send_header("Transfer-Encoding", "chunked")
                body = f"{len(body):x}\r\n".encode() + body + b"\r\n"
                if framing == "chunked":
                    body += b"0\r\n\r\n"
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = reply

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        try:
            yield server.server_port, seen
        finally:
            server.shutdown()
            thread.join()


class StreamTests(unittest.TestCase):
    def check_response(self, framing, suffix=b"", *, error=None, stop=0):
        key = "POST", "/v1/chat/completions"
        body = STREAM + suffix
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "stream"
            with fixture({key: (200, "text/event-stream", body, framing)}) as (port, seen):
                code = run({"stream": True}, out, port=port, timeout=3, stop_after_content_events=stop)
            self.assertEqual(seen, [key])
            record = json.loads((out / "result.json").read_bytes())
            self.assertEqual(record["http_status"], 200)
            self.assertFalse(record["server_cleanup_observed"])
            saved = (out / "response.body").read_bytes()
            self.assertEqual(record["saved_body_sha256"], hashlib.sha256(saved).hexdigest())
            self.assertEqual((out / "answer.txt").read_text("utf-8"), "这是" if stop else "这是人工样例。")
            if stop:
                self.assertEqual((code, record["status"]), (1, "client_stopped"))
                return
            self.assertEqual(saved, body)
            self.assertTrue(record["done"])
            self.assertEqual(record["finish_reason"], "stop")
            if error:
                self.assertEqual((code, record["status"]), (1, "client_error"))
                self.assertEqual(record["error_type"], error)
            else:
                self.assertEqual((code, record["status"]), (0, "completed_stop"))

    def test_complete_length_chunked_and_close(self):
        for framing in ("length", "chunked", "close"):
            with self.subTest(framing=framing):
                self.check_response(framing, b": end comment\n\n")

    def test_done_but_one_byte_short(self):
        self.check_response("short", error="ProtocolError")

    def test_done_but_missing_zero_chunk(self):
        self.check_response("missing-zero", error="IncompleteRead")

    def test_more_events_after_done(self):
        self.check_response("length", b"data: [DONE]\n\n", error="ProtocolError")

    def test_active_stop_keeps_only_first_content(self):
        self.check_response("short", stop=1)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.replies = {
            ("GET", "/version"): (200, "application/json", b'{"version":"0.29.0"}', "length"),
            ("GET", "/health"): (200, "text/plain", b"", "length"),
            ("GET", "/v1/models"): (200, "application/json", b'{"data":[{"id":"llm0-qwen3-06b"}]}', "chunked"),
        }

    def check_probe(self, failed=None, *, metrics=False):
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "probe"
            with fixture(self.replies) as (port, seen):
                code = probe(out, port=port, metrics=metrics)
                with self.assertRaises(FileExistsError):
                    probe(out, port=port, metrics=metrics)
            self.assertEqual(seen, list(self.replies))
            self.assertEqual(code, int(failed is not None))
            rows = json.loads((out / "records.json").read_bytes())
            self.assertEqual([r["path"] for r in rows], [path for _, path in seen])
            for i, row in enumerate(rows):
                status, _, body, _ = self.replies[seen[i]]
                self.assertEqual(row["status"], status)
                self.assertEqual(row["ok"], row["path"] != failed)
                self.assertEqual("error" in row, row["path"] == failed)
                saved = (out / f"body-{i}.bin").read_bytes()
                self.assertEqual(saved, body[:MAX_BYTES])
                self.assertEqual(row["saved_body_sha256"], hashlib.sha256(saved).hexdigest())
            return rows

    def test_empty_health_and_matching_identity(self):
        self.check_probe()

    def test_three_200s_but_wrong_model(self):
        self.replies["GET", "/v1/models"] = 200, "application/json", b'{"data":[{"id":"other"}]}', "length"
        self.assertEqual(self.check_probe("/v1/models")[-1]["ids"], ["other"])

    def test_valid_json_but_one_byte_short(self):
        self.replies["GET", "/version"] = 200, "application/json", b'{"version":"0.29.0"}', "short"
        self.assertIn("Content-Length", self.check_probe("/version")[0]["error"]["message"])

    def test_wrong_version_or_invalid_body(self):
        for body in (b'{"version":"other"}', b"not-json", b"\xff"):
            self.replies["GET", "/version"] = 200, "application/json", body, "length"
            self.check_probe("/version")

    def test_unhealthy_still_checks_models(self):
        self.replies["GET", "/health"] = 503, "text/plain", b"", "length"
        self.check_probe("/health")

    def test_metrics_only_and_body_limit(self):
        self.replies = {("GET", "/metrics"): (200, "text/plain", b"fixture_count 1\n", "length")}
        self.check_probe(metrics=True)
        for length in (MAX_BYTES, MAX_BYTES + 1):
            self.replies["GET", "/metrics"] = 200, "text/plain", b"#" * length, "length"
            self.check_probe("/metrics" if length > MAX_BYTES else None, metrics=True)
