"""Record actual agent-browser calls for the bounded chapter 1511 UI review."""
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
        [str(exe), "--session", "agentcontrol1511", *command],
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
    with Path("research/application-agent-control-browser-calls.jsonl").open(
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
        displayed = value
        if command and command[0] == "snapshot" and isinstance(value, str):
            # Keep the complete snapshot in JSONL; print the controls needed for this review.
            displayed = {"snapshot_lines": len(value.splitlines()), "controls": [
                line for line in value.splitlines()
                if any(term in line for term in (
                    "searchbox", '- option "', 'button "搜索教程"', 'button "收藏本篇"',
                    'button "已收藏"', 'link "上一节 ', 'link "零基础入门大模型"', "dialog"))
            ]}
        elif isinstance(value, dict) and "mathCount" in value and "wide" in value:
            displayed = {key: value[key] for key in (
                "title", "url", "viewport", "rootWidth", "rootScrollWidth", "mathCount", "displayMath",
                "badMath", "mathErrors", "answers", "overlays")}
            displayed["wide"] = [{key: row[key] for key in ("index", "tag", "width", "scrollWidth", "tabindex")}
                                 for row in value["wide"]]
        print(json.dumps({"label": label, "exit_code": result.returncode,
                          "elapsed_seconds": record["elapsed_seconds"],
                          "result": displayed, "stderr": result.stderr}, ensure_ascii=False))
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
