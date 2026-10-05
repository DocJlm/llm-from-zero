"""Byte and JSON rules for Lab93; no model SDK or upstream code."""
import hashlib
import json
import math


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def authored_encoding(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


def byte_identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class ResponseError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def parse_response(raw, max_bytes, max_depth):
    if len(raw) > max_bytes:
        raise ResponseError("response_bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ResponseError("utf8") from exc
    if text.startswith("\ufeff"):
        raise ResponseError("bom")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ResponseError("duplicate_key")
            result[key] = value
        return result

    def constant(_):
        raise ResponseError("nonstandard_constant")

    def inspect(value, depth=0):
        if isinstance(value, float) and not math.isfinite(value):
            raise ResponseError("nonfinite_number")
        if isinstance(value, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise ResponseError("unicode_surrogate")
        if isinstance(value, (dict, list)):
            depth += 1
            if depth > max_depth:
                raise ResponseError("json_depth")
            if isinstance(value, dict):
                for key, item in value.items():
                    inspect(key, depth)
                    inspect(item, depth)
            else:
                for item in value:
                    inspect(item, depth)
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
        inspect(value)
        return value
    except ResponseError:
        raise
    except (ValueError, RecursionError) as exc:
        raise ResponseError("json_syntax") from exc
