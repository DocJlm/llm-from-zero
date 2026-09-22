"""Record actual agent-browser calls for the bounded chapter 1503 UI review."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time


def call(exe, label, command, stdin=None, emit=True):
    started = datetime.now(timezone.utc).isoformat()
    then = time.monotonic()
    result = subprocess.run(
        [str(exe), "--session", "structured1503", *command],
        input=stdin, text=True, encoding="utf-8", errors="replace",
        capture_output=True,
    )
    record = {
        "label": label, "started_utc": started,
        "elapsed_seconds": round(time.monotonic() - then, 3),
        "command": command,
        "stdin_script": stdin,
        "exit_code": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }
    with Path("research/application-structured-browser-calls.jsonl").open(
        "a", encoding="utf-8", newline="\n"
    ) as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    value = result.stdout
    for _ in range(2):
        if not isinstance(value, str):
            break
        try:
            value = json.loads(value)
        except ValueError:
            break
    if emit:
        print(json.dumps({"label": label, "exit_code": result.returncode,
                          "elapsed_seconds": record["elapsed_seconds"],
                          "result": value, "stderr": result.stderr}, ensure_ascii=False))
    return record, value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--script", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("agent-browser command required")
    stdin = args.script.read_text(encoding="utf-8") if args.script else None
    record, _ = call(args.exe, args.label, command, stdin)
    return record["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
