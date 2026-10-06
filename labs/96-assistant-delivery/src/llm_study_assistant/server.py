"""Loopback-only, capability-authenticated API over the shared application."""

import hmac
import json
import re
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import parse_qsl, unquote, urlsplit

from .jsonio import AppError, canonical, loads, new_id, obj, require, sha
from .resources import resource_bytes, validate
from .scheduler import Scheduler


ID = r"[a-z][a-z0-9_-]{0,79}"
JSON_TYPE = re.compile(r'application/json(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?\s*', re.I)


def load_web_assets():
    manifest = loads(resource_bytes("web-assets-manifest.json"))
    require(manifest.get("schema_version") == "lab96.web-assets.v1" and isinstance(manifest.get("files"), list), "frontend_assets_missing")
    assets = {}
    for entry in manifest["files"]:
        path = entry["path"]
        require(path == "index.html" or re.fullmatch(r"assets/[A-Za-z0-9._-]+", path) is not None, "frontend_assets_invalid")
        require(path not in assets, "frontend_assets_invalid")
        raw = resource_bytes("web/" + path)
        require(len(raw) == entry["bytes"] and sha(raw) == entry["sha256"], "frontend_assets_invalid")
        assets["/" if path == "index.html" else "/" + path] = (raw, entry["media_type"])
    require("/" in assets, "frontend_assets_missing")
    return assets


def error_status(code):
    if code == "unauthorized":
        return 401
    if code in ("host_mismatch", "origin_mismatch", "source_forbidden", "collection_scope", "note_write_forbidden", "review_forbidden", "mode_forbidden") or code.endswith("_scope"):
        return 403
    if code in ("record_missing", "not_found"):
        return 404
    if code == "method_not_allowed":
        return 405
    if code.endswith("_conflict") or code in ("runtime_busy", "workspace_busy", "database_busy", "queue_full", "already_terminal", "source_stale", "draft_unavailable"):
        return 409
    if code in ("request_body_limit", "body_too_large"):
        return 413
    if code == "unsupported_media_type":
        return 415
    if code in ("service_unavailable", "frontend_assets_missing", "frontend_assets_invalid", "worker_cleanup_unknown"):
        return 503
    if code in ("internal_error", "transaction_unknown", "record_integrity", "artifact_integrity", "record_digest"):
        return 500
    return 400


class LocalServer(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True
    allow_reuse_address = False
    request_queue_size = 8

    def __init__(self, address, service):
        self.service = service
        self.slots = threading.BoundedSemaphore(8)
        super().__init__(address, Handler)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            # Bounded local overload reply; it contains no session information.
            body = canonical(obj("api_error", error_code="service_unavailable", message="连接繁忙，请稍后再试。",
                                 correlation_id=new_id("error"), retryable=False))
            try:
                request.settimeout(1)
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nCache-Control: no-store\r\nContent-Type: application/json\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        # Do not log raw request lines, headers, or capability values.
        pass


class HTTPService:
    def __init__(self, runtime, *, port=None, assets=None):
        self.runtime = runtime
        self.assets = load_web_assets() if assets is None else assets
        with runtime.store.snapshot() as con:
            config, _, _ = runtime._context(con)
        chosen = int(config["app_port"]) if port is None else port
        require(type(chosen) is int and 0 <= chosen <= 65535, "invalid_port")
        self.capability = secrets.token_urlsafe(32)
        self.server = LocalServer(("127.0.0.1", chosen), self)
        self.port = self.server.server_address[1]
        self.authority = "127.0.0.1" if self.port == 80 else "127.0.0.1:" + str(self.port)
        self.origin = "http://" + self.authority
        self.scheduler = Scheduler(runtime)
        self.thread = None
        self.closed = False

    def start(self):
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .05}, name="llm-study-http", daemon=False)
        self.thread.start()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.thread:
            self.server.shutdown()
            self.thread.join(timeout=2)
        self.server.server_close()
        self.scheduler.close()
        self.capability = ""

    def status(self):
        require(self.scheduler.failed is None, "service_unavailable")
        value = self.runtime.status()
        value["frontend_binding"] = dict(host="127.0.0.1", port=self.port)
        return validate(value, "RuntimeStatus", "record_schema")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "llm-study"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(5)
        # Bound a slow trickle across repeated socket reads as well as each
        # individual read. Connections carry one request, with no keep-alive.
        self.deadline = threading.Timer(10, self._expire)
        self.deadline.daemon = True
        self.deadline.start()

    def _expire(self):
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def finish(self):
        self.deadline.cancel()
        super().finish()

    def log_message(self, *_):
        pass

    def handle_expect_100(self):
        self._error(AppError("unsupported_expectation"))
        return False

    def send_error(self, code, message=None, explain=None):
        self._error(AppError("method_not_allowed" if code == 501 else "invalid_http"))

    def _reply(self, status, value, media_type="application/json; charset=utf-8"):
        body = value if isinstance(value, bytes) else canonical(value)
        self.close_connection = True
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, exc):
        code = "invalid_json" if exc.code == "json_bom" else exc.code
        message = {"unauthorized": "连接令牌无效，请从本次启动终端重新复制。",
                   "source_stale": "资料版本已更新，请重新计算后再保存。",
                   "source_forbidden": "当前资料范围已变化，这份内容不可显示或保存。",
                   "queue_full": "已有四个问题在排队，请等待或取消后再提交。",
                   "revision_conflict": "笔记或配置已被更新，请重新打开后再修改。",
                   "transaction_unknown": "保存结果尚不能确认，请先查询原操作ID。"}.get(code, code)
        self._reply(error_status(code), validate(obj("api_error", error_code=code, message=message,
                                                   correlation_id=new_id("error"), retryable=False), "ApiError", "record_schema"))

    def _boundary(self, is_api):
        service = self.server.service
        for name in ("Host", "Origin", "Authorization", "Content-Type"):
            require(len(self.headers.get_all(name, [])) <= 1, "ambiguous_headers")
        require(sum(len(k.encode("utf-8")) + len(v.encode("utf-8")) for k, v in self.headers.items()) <= 16384, "ambiguous_headers")
        valid_hosts = {service.authority} | ({"127.0.0.1:80"} if service.port == 80 else set())
        require(self.headers.get("Host") in valid_hosts, "host_mismatch")
        origin = self.headers.get("Origin")
        require(origin is None or origin == service.origin, "origin_mismatch")
        if is_api:
            authorization = self.headers.get("Authorization", "")
            expected = "Bearer " + service.capability
            require(bool(service.capability) and hmac.compare_digest(authorization.encode("utf-8"), expected.encode("ascii")), "unauthorized")
        require(not self.headers.get_all("Transfer-Encoding", []), "unsupported_transfer_encoding")
        lengths = self.headers.get_all("Content-Length", [])
        require(len(lengths) <= 1, "ambiguous_length")
        if lengths:
            require(re.fullmatch(r"[0-9]{1,10}", lengths[0]) is not None, "ambiguous_length")
        if self.command == "GET":
            require(not lengths or int(lengths[0]) == 0, "unexpected_body")
            return None
        require(self.command == "POST", "method_not_allowed")
        require(bool(lengths), "missing_length")
        length = int(lengths[0])
        require(length <= 262144, "request_body_limit")
        require(JSON_TYPE.fullmatch(self.headers.get("Content-Type", "")) is not None, "unsupported_media_type")
        raw = self.rfile.read(length)
        require(len(raw) == length, "incomplete_request_body")
        return loads(raw, cap=262144)

    @staticmethod
    def _query(query, allowed):
        try:
            pairs = parse_qsl(query, keep_blank_values=True, strict_parsing=True, encoding="utf-8", errors="strict", max_num_fields=8)
        except (ValueError, UnicodeError) as exc:
            raise AppError("invalid_query") from exc
        require(len({k for k, _ in pairs}) == len(pairs) and all(k in allowed for k, _ in pairs), "invalid_query")
        return dict(pairs)

    @staticmethod
    def _number(value, default, maximum):
        if value is None:
            return default
        require(re.fullmatch(r"[0-9]{1,5}", value) is not None, "invalid_query")
        number = int(value)
        require(0 <= number <= maximum, "invalid_query")
        return number

    def _dispatch(self):
        service = self.server.service
        require(len(self.path) <= 4096, "not_found")
        target = urlsplit(self.path)
        require(not target.scheme and not target.netloc and not target.fragment, "not_found")
        try:
            path = unquote(target.path, encoding="utf-8", errors="strict")
        except UnicodeError as exc:
            raise AppError("not_found") from exc
        require("\\" not in path and "\x00" not in path and ".." not in path.split("/"), "not_found")
        is_api = path.startswith("/api/")
        body = self._boundary(is_api)
        method = self.command
        if not is_api:
            require(method == "GET", "method_not_allowed")
            require(not target.query and path in service.assets, "not_found")
            raw, media = service.assets[path]
            self._reply(200, raw, media)
            return
        runtime = service.runtime
        list_routes = ("/api/tasks", "/api/notes")
        if path == "/api/status":
            self._query(target.query, set()); require(method == "GET", "method_not_allowed")
            self._reply(200, service.status()); return
        if path in list_routes and method == "GET":
            q = self._query(target.query, {"limit", "cursor"})
            fn = runtime.tasks if path.endswith("tasks") else runtime.notes
            self._reply(200, fn(self._number(q.get("limit"), 20, 100), q.get("cursor"))); return
        if path in ("/api/tasks", "/api/asks", "/api/notes", "/api/reviews"):
            self._query(target.query, set()); require(method == "POST", "method_not_allowed")
            if path == "/api/asks":
                validate(body, "AskRequest")
                require(body["mode"] in ("extract", "generate"), "mode_forbidden")
                self._reply(202, service.scheduler.submit(body))
            else:
                functions = {"/api/tasks": runtime.create_task, "/api/notes": runtime.save_note, "/api/reviews": runtime.review}
                self._reply(201 if path == "/api/tasks" else 200, functions[path](body))
            return
        match = re.fullmatch(r"/api/tasks/(" + ID + r")(/attempts)?", path)
        if match:
            require(method == "GET", "method_not_allowed")
            if match[2]:
                q = self._query(target.query, {"limit", "cursor"})
                result = runtime.history(match[1], self._number(q.get("limit"), 20, 100), q.get("cursor"))
            else:
                self._query(target.query, set()); result = runtime.read_task(match[1])
            self._reply(200, result); return
        match = re.fullmatch(r"/api/attempts/(" + ID + r")(?:/(cancel|recompute))?", path)
        if match:
            aid, action = match.groups()
            if action:
                require(method == "POST", "method_not_allowed"); self._query(target.query, set())
                validate(body, "CancelRequest" if action == "cancel" else "RecomputeRequest")
                require(body["attempt_id" if action == "cancel" else "source_attempt_id"] == aid, "request_binding")
                self._reply(200 if action == "cancel" else 202,
                            runtime.cancel(body) if action == "cancel" else service.scheduler.recompute(body))
            else:
                require(method == "GET", "method_not_allowed")
                q = self._query(target.query, {"after_seq", "artifact_id"})
                self._reply(200, runtime.read_attempt(aid, q.get("artifact_id"), self._number(q.get("after_seq"), 0, 10000)))
            return
        match = re.fullmatch(r"/api/notes/(" + ID + r")/source", path)
        if match:
            require(method == "GET", "method_not_allowed"); self._query(target.query, set())
            self._reply(200, runtime.note_source(match[1])); return
        match = re.fullmatch(r"/api/(notes|operations)/(" + ID + r")", path)
        if match:
            require(method == "GET", "method_not_allowed"); self._query(target.query, set())
            self._reply(200, runtime.read_note(match[2]) if match[1] == "notes" else runtime.operation(match[2])); return
        raise AppError("not_found")

    def do_GET(self):
        try:
            self._dispatch()
        except AppError as exc:
            if self.command == "GET" and exc.code in ("task_scope", "attempt_scope", "note_scope", "operation_scope"):
                exc = AppError("not_found")
            try:
                self._error(exc)
            except OSError:
                pass
        except (OSError, TimeoutError):
            self.close_connection = True
        except Exception:
            try:
                self._error(AppError("internal_error"))
            except OSError:
                pass

    do_POST = do_GET
    do_PUT = do_GET
    do_PATCH = do_GET
    do_DELETE = do_GET
    do_HEAD = do_GET
    do_OPTIONS = do_GET
    do_TRACE = do_GET
    do_CONNECT = do_GET
