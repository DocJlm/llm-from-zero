"""Native Kineto export through an ASCII filename; no Torch import or execution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile


def ascii_temp_root():
    root = Path(tempfile.gettempdir()).resolve()
    if not str(root).isascii():
        raise RuntimeError("Kineto export requires an ASCII temporary directory; set TEMP/TMP before starting Python")
    return root


def export_native_trace(profiler, destination):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    root = ascii_temp_root()
    # Close the Python handle before the native Windows writer opens the file.
    with tempfile.NamedTemporaryFile(prefix="llm0-profiler-", suffix=".json",
                                     dir=root, delete=False) as handle:
        temporary = Path(handle.name)
    if temporary.parent.resolve() != root:
        raise RuntimeError("unexpected temporary-file parent")
    try:
        profiler.export_chrome_trace(str(temporary))
        raw = temporary.read_bytes()
        if not raw:
            raise RuntimeError("Kineto returned without writing a trace")
        parsed = json.loads(raw)
        events = parsed.get("traceEvents")
        if not isinstance(events, list) or not any(e.get("ph") == "X" for e in events):
            raise RuntimeError("native trace has no complete-duration events")
        with destination.open("xb") as handle:
            handle.write(raw)
        if destination.read_bytes() != raw:
            raise RuntimeError("native trace copy changed bytes")
        return {"file": destination.name, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "ascii_native_path": True, "byte_identical_copy": True}
    finally:
        temporary.unlink(missing_ok=True)
