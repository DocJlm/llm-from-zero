"""Authored hostile/normal stdout peer; not shipped in the runtime package."""

import base64
import json
import os
import sys

from llm_study_assistant.jsonio import canonical
from llm_study_assistant.transport_protocol import read_frame


case = json.loads(open(sys.argv[1], encoding="utf-8").read())
start = read_frame(sys.stdin.buffer)
control = case["control"]
if "raw_stdout" in control:
    sys.stdout.buffer.write(base64.b64decode(control["raw_stdout"]["base64"]))
if "stdout_repeat_ascii" in control:
    item = control["stdout_repeat_ascii"]
    sys.stdout.buffer.write(item["byte"].encode("ascii") * item["count"] + (b"\n" if item["append_newline"] else b""))
if "stderr_repeat_ascii" in control:
    item = control["stderr_repeat_ascii"]
    sys.stderr.buffer.write(item["byte"].encode("ascii") * item["count"])
    sys.stderr.buffer.flush()

substitutions = {"{{NONCE}}": start["nonce"], "{{OWNED_PID}}": os.getpid(),
                 "{{OWNED_PID_PLUS_ONE}}": os.getpid() + 1,
                 "{{EXPECTED_EXECUTABLE}}": sys.executable, "{{EXPECTED_PREFIX}}": sys.prefix}
for original in case["frames"]:
    frame = {k: substitutions.get(v, v) if isinstance(v, str) else v for k, v in original.items()}
    sys.stdout.buffer.write(canonical(frame) + b"\n")
    sys.stdout.buffer.flush()
    if frame["type"] == "connected" and not control.get("ignore_grant_gate"):
        grant = read_frame(sys.stdin.buffer)
        assert grant == dict(version=1, nonce=start["nonce"], seq=2, type="grant_send")
sys.stdout.buffer.flush()
raise SystemExit(case["exit_code"])
