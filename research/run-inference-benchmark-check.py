"""One recorded offline Lab81 check, after the bounded static review closed."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/inference-benchmark-lab-test.json"
EXPECTED = {
    "labs/81-inference-benchmark/cases.json": "e08b2db77690c1f9cd7ab918b01c16bdb15c8a0ff24e29e0f244ada96a254e24",
    "labs/81-inference-benchmark/run.py": "81e0c3e5d1932c047cf85b32afb5283fba7b1eddea8cb0997a19f4a18cf85669",
    "labs/81-inference-benchmark/summary.py": "6fac2b3cd42797d9b338072d9daf8d32ae3188cab3a7434303f328d2f6cc945e",
    "labs/81-inference-benchmark/README.md": "05a0b0fb1b495985ad4521a303276b2d6920aa7e3088141a4fac0431188c6eab",
    "labs/81-inference-benchmark/test_benchmark.py": "7bbbfce986936c314e5ae3f3b402c5627b62ed64b720cac5a557e068b60f348f",
}


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


if OUT.exists():
    raise SystemExit("A recorded result already exists; do not repeat this check without a new reason.")
inputs = [identity(name) for name in EXPECTED]
for item in inputs:
    assert item["sha256"] == EXPECTED[item["path"]], item
inputs += [identity(name) for name in (
    "labs/80-model-service/client.py",
    "labs/80-model-service/request.json",
    "research/reading/inference-benchmark-lab-author-note.md",
    "research/reading/inference-benchmark-lab-independent-review.md",
)]
command = [sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover", "-s",
           "labs/81-inference-benchmark", "-p", "test_benchmark.py", "-v"]
started = datetime.now(timezone.utc).isoformat()
clock = time.perf_counter()
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                        encoding="utf-8", errors="strict", check=False)
report = {
    "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
    "command": command, "python": sys.version, "inputs": inputs,
    "elapsed_wall_seconds": time.perf_counter() - clock,
    "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr,
    "passed": result.returncode == 0,
    "scope": "One invocation of eight offline unit tests. Temporary artificial records, preset clocks and mocked launch calls. No actual Lab80 client, real request subprocess, thread pool, socket, model, GPU query or benchmark was run. The wrapper launches only the unittest interpreter; test timings are not model measurements.",
}
with OUT.open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(result.stdout, end="")
print(result.stderr, end="")
print("Recorded:", OUT)
raise SystemExit(result.returncode)
