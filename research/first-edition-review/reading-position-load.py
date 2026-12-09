"""Observe asynchronous insertions above a saved paragraph at a fixed width."""
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

JS = Path(__file__).with_suffix(".js")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
SLUGS = ["course/16-multimodal/image-diffusion","labs/faithful-cells","papers/kimi-linear","models/kimi-linear","resources/memory-ledger"]


def run(cli, phase):
    work = ROOT / ".references/reading-position" / phase
    work.mkdir(parents=True, exist_ok=True)
    out = ROOT / "output/playwright/reading-position"
    out.mkdir(parents=True, exist_ok=True)
    config = dict(root=URL, slugs=SLUGS, phase=phase, out=out.as_posix())
    flow = work / "timeline.js"
    flow.write_bytes(JS.read_text("utf8").replace("__CONFIG__", json.dumps(config)).encode())
    command = ["node", cli, "-s=position-" + secrets.token_hex(4)]
    try:
        subprocess.run(command + ["open", URL + "/"], capture_output=True, check=True, timeout=100)
        proc = subprocess.run(command + ["--raw","run-code","--filename",str(flow)], capture_output=True, timeout=280)
        (work / "timeline.log").write_bytes(proc.stdout + proc.stderr)
        assert proc.returncode == 0 and proc.stdout.strip().startswith(b"{"), (proc.stdout + proc.stderr)[:1300]
        results = json.loads(proc.stdout)
    finally:
        subprocess.run(command + ["close"], capture_output=True, timeout=60)
    assert not results["errors"] and results["frames"][-1]["modes"] == 7
    return results


if __name__ == "__main__":
    assert __debug__
    cli, phase = sys.argv[1:]
    assert phase in ("before","after")
    stem = "part13-dock" if phase == "before" else "reading-position"
    data = run(cli,phase)
    data.update(commit=read(HERE / (stem + "-build.json"))["commit"],script=digest(JS),
                scope="本机 Chromium 360 × 860，点最近阅读链接后一段时间的逐帧变化。仅保留采样值变化时刻，不据此推算其他设备速度。")
    write(HERE / ("reading-position-load-" + phase + ".json"),data)
    print(data["frames"][:4],data["frames"][-1],data["actions"])
    if phase=="after":
        assert abs(data["frames"][-1]["top"] - data["start"]["top"]) <= 2
        assert data["actions"]["fragment"] and data["actions"]["manual"]
