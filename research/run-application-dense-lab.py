"""Record one formal CLI run without overwriting earlier output or inventing results."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parents[1]
out = root / "labs/89-retrieval-vectors/results/reference-v1"
record_path = root / "research/application-dense-run-v1.json"
assert not out.exists() and not record_path.exists()
command = [str(root / ".venv-dense/Scripts/python.exe"), "-X", "utf8", "-B",
           "labs/89-retrieval-vectors/retrieval.py", "--out", str(out)]
sources = []
for name in ["retrieval.py", "test_retrieval.py", "README.md"]:
    path = root / "labs/89-retrieval-vectors" / name
    raw = path.read_bytes()
    sources.append({"path": path.relative_to(root).as_posix(), "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest()})
record = {"started_utc": datetime.now(timezone.utc).isoformat(), "command": command,
          "out": out.relative_to(root).as_posix(), "sources": sources, "status": "started"}
record_path.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
stamp = time.perf_counter()
result = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=1200)
record.update(completed_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter()-stamp,
              returncode=result.returncode, status="completed" if result.returncode==0 else "failed",
              stdout=result.stdout, stderr=result.stderr, model_training=False, cloud_GPU=False)
record_path.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(record, ensure_ascii=False, indent=2))
raise SystemExit(result.returncode)
