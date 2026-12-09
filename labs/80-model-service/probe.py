"""Check the three Lab80 routes, or collect one metrics snapshot on loopback."""
import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path

from client import MAX_BYTES, ProtocolError, body_chunks, write_json

VERSION = "0.29.0"
ALIAS = "llm0-qwen3-06b"
ROUTES = ("/version", "/health", "/v1/models")


def validate(route, body, record):
    if route == "/health":
        return  # HTTP 200 is sufficient here. The response may be empty.
    text = body.decode("utf-8")
    if route == "/metrics":
        if not text.strip():
            raise ProtocolError("empty metrics snapshot")
        return  # No Prometheus parsing or inference about counter values.
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ProtocolError("expected a JSON object")
    if route == "/version":
        record["version"] = value.get("version")
        if record["version"] != VERSION:
            raise ProtocolError("expected version " + VERSION)
    else:
        models = value.get("data")
        if not isinstance(models, list) or not all(
                isinstance(m, dict) and isinstance(m.get("id"), str) for m in models):
            raise ProtocolError("expected data with model IDs")
        record["ids"] = [m["id"] for m in models]
        if ALIAS not in record["ids"]:
            raise ProtocolError("missing model " + ALIAS)


def probe(out, *, port=8000, metrics=False):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    records = []
    routes = ("/metrics",) if metrics else ROUTES
    for index, route in enumerate(routes):
        path = out / f"body-{index}.bin"
        record = dict(path=route, address=f"http://127.0.0.1:{port}", ok=False,
                      started_utc=datetime.now(timezone.utc).isoformat(),
                      file=path.name, body_limit_bytes=MAX_BYTES)
        records.append(record)
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        with path.open("xb") as raw:
            try:
                conn.request("GET", route, headers={"Connection": "close"})
                with conn.getresponse() as response:
                    record["status"] = response.status
                    record["headers"] = response.getheaders()
                    body = b"".join(body_chunks(response, raw))
                    if response.status != 200:
                        raise ProtocolError(f"HTTP {response.status}")
                    validate(route, body, record)
                    record["ok"] = True
            except (OSError, http.client.HTTPException, ValueError, RecursionError) as exc:
                record["error"] = {"type": type(exc).__name__, "message": str(exc)}
            finally:
                conn.close()
        saved = path.read_bytes()
        record.update(saved_body_bytes=len(saved), saved_body_sha256=hashlib.sha256(saved).hexdigest())
        write_json(out / "records.json", records)
        print(route, record.get("status", "-"), "OK" if record["ok"] else record["error"]["message"])
    return 0 if all(row["ok"] for row in records) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--metrics", action="store_true")
    raise SystemExit(probe(**vars(parser.parse_args())))
