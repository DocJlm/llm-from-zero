"""Record bounded 1311 browser actions; never import a lab or a model.

The first browser open must be a direct CLI command, outside this wrapper,
to avoid the previously observed daemon stdout startup issue.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--label", required=True)
parser.add_argument("--stdin-file")
parser.add_argument("command", nargs=argparse.REMAINDER)
args = parser.parse_args()
if not args.command:
    parser.error("A browser command is required")
if args.command[0] == "eval" and not args.stdin_file:
    parser.error("Complex JavaScript must use --stdin-file and eval --stdin")

stdin_code = Path(args.stdin_file).read_text(encoding="utf-8") if args.stdin_file else None
command = [
    "npx.cmd", "--yes", "agent-browser@0.38.1",
    "--session", "llm0-benchmark-qa", *args.command,
]
result = subprocess.run(
    command, input=stdin_code, text=True, encoding="utf-8",
    capture_output=True, check=False,
)
item = {
    "label": args.label,
    "utc": datetime.now(timezone.utc).isoformat(),
    "command": command,
    "exit_code": result.returncode,
    "stdout": result.stdout,
    "stderr": result.stderr,
}
if stdin_code is not None:
    item["stdin_code"] = stdin_code
try:
    item["parsed"] = json.loads(result.stdout)
except json.JSONDecodeError:
    pass

target = Path("research/inference-benchmark-browser.json")
record = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {
    "schema_version": 1,
    "session": "llm0-benchmark-qa",
    "preview_port": None,
    "scope": (
        "1311 UI only; 1310 outgoing pager only; no clipboard read, "
        "model/weight/GGUF download, lab, conversion, inference, or rebuild"
    ),
    "startup": None,
    "events": [],
}
record["events"].append(item)
target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(result.stdout)
if result.stderr:
    print(result.stderr)
raise SystemExit(result.returncode)
