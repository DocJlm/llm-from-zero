"""Strict byte parsing and canonical identities shared by every entry point."""

import hashlib
import json
import math
import time
import uuid


class AppError(Exception):
    def __init__(self, code, message=None, *, outcome=None):
        self.code = code
        self.message = message or code
        self.outcome = outcome
        super().__init__(self.message)


def require(condition, code, message=None):
    if not condition:
        raise AppError(code, message)


def utc_us():
    return time.time_ns() // 1000


def new_id(prefix):
    return prefix + "-" + uuid.uuid4().hex


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise AppError("invalid_internal_json") from exc


def digest(value):
    return sha(canonical(value))


def seal(value, field):
    value[field] = digest({k: v for k, v in value.items() if k != field})
    return value


def verify_seal(value, field):
    require(value.get(field) == digest({k: v for k, v in value.items() if k != field}),
            "record_digest")


def obj(kind, **fields):
    return dict(schema_version="lab96.v1", kind=kind, **fields)


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate_json_key")
        value[key] = item
    return value


def _finite(text):
    value = float(text)
    require(math.isfinite(value), "nonfinite_json")
    return value


def _constant(_text):
    raise AppError("nonfinite_json")


def _unicode(value):
    if isinstance(value, str):
        require(not any(0xD800 <= ord(c) <= 0xDFFF for c in value), "surrogate_json")
    elif isinstance(value, dict):
        for key, item in value.items():
            _unicode(key)
            _unicode(item)
    elif isinstance(value, list):
        for item in value:
            _unicode(item)


def loads(raw, *, cap=262144, max_depth=16):
    require(isinstance(raw, bytes), "json_bytes_required")
    require(len(raw) <= cap, "body_too_large")
    require(not raw.startswith(b"\xef\xbb\xbf"), "json_bom")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise AppError("invalid_utf8") from exc
    # Bound nesting before invoking Python's recursive JSON decoder. Brackets in
    # strings and escaped quotes do not affect this counter.
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            require(depth <= max_depth, "json_depth")
        elif char in "]}":
            depth -= 1
    try:
        value = json.loads(text, object_pairs_hook=_pairs,
                           parse_float=_finite, parse_constant=_constant)
    except (ValueError, RecursionError) as exc:
        raise AppError("invalid_json") from exc
    _unicode(value)
    return value
