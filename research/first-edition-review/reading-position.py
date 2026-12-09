"""Compare a fixed passage after reopening a chapter from the reader's own recent list."""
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
    flow = work / "check.js"
    flow.write_bytes(JS.read_text("utf8").replace("__CONFIG__", json.dumps(config)).encode())
    command = ["node", cli, "-s=position-" + secrets.token_hex(4)]
    try:
        subprocess.run(command + ["open", URL + "/"], capture_output=True, check=True, timeout=100)
        proc = subprocess.run(command + ["--raw","run-code","--filename",str(flow)], capture_output=True, timeout=280)
        (work / "check.log").write_bytes(proc.stdout + proc.stderr)
        assert proc.returncode == 0 and proc.stdout.strip().startswith(b"{"), (proc.stdout + proc.stderr)[:1300]
        results = json.loads(proc.stdout)
    finally:
        subprocess.run(command + ["close"], capture_output=True, timeout=60)
    assert not results["errors"],results["errors"]
    assert len(results["checks"]) == 15
    results["shots"] = {k: digest(out / k) for k in results["shots"]}
    return results


if __name__ == "__main__":
    assert __debug__
    cli, phase = sys.argv[1:]
    assert phase in ("before","after")
    stem = "part13-dock" if phase == "before" else "reading-position"
    build = read(HERE / (stem + "-build.json"))
    dist = ROOT / "docs/.vitepress/dist/zh-cn"
    math = {r["slug"]:r["html_sha256"] for r in read(HERE.parent / "proof-pages-v1/production-math.json")["files"]}
    pages = {slug:digest(dist / (slug + ".html")) for slug in SLUGS}
    assert all(math[k] == v for k,v in pages.items())
    results = run(cli,phase)
    rows = results["checks"]
    passed = sum(row["ok"] for row in rows)
    print(passed, [(r["slug"],r["before"]["width"],round(r["delta"])) for r in rows])
    assert all(r["before"]["visible"] and r["before"]["at"]==r["before"]["heading"] for r in rows)
    if phase == "after":
        original = read(HERE / "reading-position-before.json")
        assert original["script"] == digest(JS)
        for old,new in zip(original["checks"],rows,strict=True):
            assert old["slug"] == new["slug"] and old["index"] == new["index"]
            assert old["before"]["excerpt"] == new["before"]["excerpt"]
        assert passed == 15
    result = dict(commit=build["commit"],script=digest(JS),pages=pages,passed=passed,
                  scope="本地 Chromium 中以同一浏览器的最近阅读链接返回。视口高 860 像素，在 y=128 处核对原段落内相对位置，容差 2 像素，另查小节标识。无跨设备同步。",**results)
    write(HERE / ("reading-position-" + phase + ".json"),result)
