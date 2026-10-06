"""Small, stdlib-only framing and header rules shared with the network child."""

import base64
import re
from functools import lru_cache
from importlib.resources import files

from .jsonio import AppError, canonical, loads, require


FRAME_CAP = 16384
BODY_CAP = 1048576
TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


def decode64(text, cap):
    require(isinstance(text, str) and len(text) <= 4 * ((cap + 2) // 3), "worker_protocol")
    try:
        raw = base64.b64decode(text, validate=True)
    except (ValueError, UnicodeError) as exc:
        raise AppError("worker_protocol") from exc
    require(len(raw) <= cap, "worker_protocol")
    return raw


@lru_cache(maxsize=1)
def extension_limits():
    try:
        raw = files("llm_study_assistant").joinpath("data/runtime-extension-limits.json").read_bytes()
    except OSError as exc:
        raise AppError("package_resource_missing", "data/runtime-extension-limits.json") from exc
    value = loads(raw, cap=2048)
    expected = dict(schema_version="lab96.extensions.v1", kind="runtime_extension_limits",
                    values=dict(extract_candidate_bytes=65536, worker_start_frame_bytes=65536))
    require(value == expected and all(type(v) is int for v in value["values"].values()), "package_data_schema")
    return value["values"]


def encoded_frame(value, *, cap=FRAME_CAP):
    raw = canonical(value) + b"\n"
    require(len(raw) <= cap, "worker_protocol")
    return raw


def read_frame(stream, *, cap=FRAME_CAP):
    raw = stream.readline(cap + 1)
    require(raw.endswith(b"\n") and len(raw) <= cap, "worker_protocol")
    value = loads(raw, cap=cap)
    require(isinstance(value, dict), "worker_protocol")
    return value


def headers_shape(headers):
    require(isinstance(headers, list) and len(headers) <= 32, "backend_headers")
    total = 0
    for pair in headers:
        require(isinstance(pair, list) and len(pair) == 2, "backend_headers")
        name, value = pair
        require(isinstance(name, str) and isinstance(value, str) and 1 <= len(name) <= 128 and
                len(value) <= 2048 and TOKEN.fullmatch(name) is not None, "backend_headers")
        require(all((ord(char) >= 32 and ord(char) != 127) or char == "\t" for char in value), "backend_headers")
        total += len(name.encode("utf-8")) + len(value.encode("utf-8"))
    require(total <= 4096, "backend_headers")
    return headers


def header_values(headers, name):
    return [v for k, v in headers if k.lower() == name]


def framing(headers):
    lengths = header_values(headers, "content-length")
    transfers = header_values(headers, "transfer-encoding")
    require(len(lengths) <= 1 and len(transfers) <= 1 and not (lengths and transfers), "backend_headers")
    if lengths:
        require(re.fullmatch(r"[0-9]+", lengths[0].strip()) is not None, "backend_headers")
        return "length", int(lengths[0])
    if transfers:
        require(transfers[0].strip().lower() == "chunked", "backend_headers")
        return "chunked", None
    return "close", None


def content_error(headers):
    encodings = header_values(headers, "content-encoding")
    if len(encodings) > 1 or (encodings and encodings[0].strip().lower() != "identity"):
        return "backend_encoding"
    types = header_values(headers, "content-type")
    if len(types) != 1 or re.fullmatch(
            r'application/json(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?\s*', types[0], re.I) is None:
        return "backend_content_type"
    return None
