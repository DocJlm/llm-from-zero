"""Acquire fixed Python text references, never execute the acquired code."""
from pathlib import Path
from urllib.request import urlopen
from datetime import datetime, timezone
from hashlib import sha256
import json

base = Path(__file__).resolve().parent.parent
folder = base / ".references/inference-benchmark/driver"
folder.mkdir(parents=True, exist_ok=False)
records = []
for name in ("Doc/library/subprocess.rst", "Doc/library/concurrent.futures.rst",
             "Lib/subprocess.py", "Lib/concurrent/futures/thread.py"):
    url = "https://raw.githubusercontent.com/python/cpython/v3.12.10/" + name
    with urlopen(url, timeout=30) as response:
        body = response.read()
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    records.append({"path": path.relative_to(base).as_posix(), "upstream_path": name,
                    "url": url, "bytes": len(body), "sha256": sha256(body).hexdigest(),
                    "lines": len(body.splitlines()), "acquired_utc": datetime.now(timezone.utc).isoformat(),
                    "reading_status_at_acquisition": "not_yet_read"})
(folder / "acquisition.json").write_bytes((json.dumps(records, indent=2) + "\n").encode())
print(json.dumps(records, indent=2))
