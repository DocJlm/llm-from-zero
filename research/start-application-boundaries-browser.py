"""Bootstrap one new browser session with file output handles, not inherited pipes."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()
command = [args.exe, "--session", "boundaries1513", "open",
           "http://127.0.0.1:4295/llm-from-zero/zh-cn/course/15-applications/untrusted-data-and-permissions"]
stdout_path = Path("research/application-boundaries-browser-start.stdout")
stderr_path = Path("research/application-boundaries-browser-start.stderr")
started = datetime.now(timezone.utc).isoformat()
then = time.monotonic()
with stdout_path.open("xb") as out, stderr_path.open("xb") as err:
    child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        returncode = child.wait(timeout=45)
        status = "cli_completed"
    except subprocess.TimeoutExpired:
        returncode = child.poll()
        status = "cli_observation_timed_out_check_same_session"
record = {
    "status": status, "pid": child.pid, "started_utc": started, "elapsed_seconds": time.monotonic() - then,
    "command": command, "exit_code": returncode,
    "stdout": stdout_path.read_text(encoding="utf-8"), "stderr": stderr_path.read_text(encoding="utf-8"),
    "note": "Timeout is not browser failure and does not authorize restart; inspect the same session.",
}
with Path("research/application-boundaries-browser-start.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(record, ensure_ascii=False))
