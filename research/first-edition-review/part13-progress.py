"""Exercise progress drags, menu buttons, restoration, keyboard and emulated tap."""
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

JS = Path(__file__).with_suffix(".js")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"


def browser(cli):
    phase = "progress"
    out = ROOT / "output/playwright/part13-network"
    out.mkdir(parents=True, exist_ok=True)
    work = ROOT / ".references/service-20261210" / phase
    work.mkdir(parents=True, exist_ok=True)
    flow = work / "progress.js"
    data = dict(root=URL, out=out.as_posix())
    flow.write_bytes(JS.read_text("utf8").replace("__CONFIG__", json.dumps(data)).encode())
    cmd = ["node", cli, "-s=progress-" + secrets.token_hex(4)]
    try:
        subprocess.run(cmd + ["open", URL + "/"], check=True, capture_output=True, timeout=90)
        proc = subprocess.run(cmd + ["--raw", "run-code", "--filename", str(flow)],
                              capture_output=True, timeout=160)
        (work / "run.log").write_bytes(proc.stdout + proc.stderr)
        assert proc.returncode == 0 and proc.stdout.strip().startswith(b"{"), (proc.stdout + proc.stderr)[:1100]
        result = json.loads(proc.stdout)
    finally:
        subprocess.run(cmd + ["close"], capture_output=True, timeout=60)
    assert not result["errors"] and len(result["checks"]) == 4, result
    return result


if __name__ == "__main__":
    assert __debug__
    result = browser(sys.argv[1])
    data = dict(commit=read(HERE / "part13-dock-build.json")["commit"], script=digest(JS),
                scope="本地 Chromium。鼠标在窄屏横拖、桌面竖拖并反向，另开触摸上下文模拟轻触。非真机。",
                **result)
    print(data)
    write(Path(__file__).with_suffix(".json"), data)
