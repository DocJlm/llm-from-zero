"""Compare copied Bash snippets with Git sources. Only inert Bash substitutes run."""
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT, HERE, read, write, digest

JS = Path(__file__).with_suffix(".js")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"


def browser(cli, after):
    phase = "after" if after else "before"
    out = ROOT / "output/playwright/part13-network"
    out.mkdir(parents=True, exist_ok=True)
    work = ROOT / ".references/service-20261210" / phase
    work.mkdir(parents=True, exist_ok=True)
    flow = work / "copy.js"
    data = dict(root=URL, out=out.as_posix(), after=after)
    flow.write_bytes(JS.read_text("utf8").replace("__CONFIG__", json.dumps(data)).encode())
    cmd = ["node", cli, "-s=copy-" + secrets.token_hex(4)]
    try:
        subprocess.run(cmd + ["open", URL + "/"], check=True, capture_output=True, timeout=90)
        proc = subprocess.run(cmd + ["--raw", "run-code", "--filename", str(flow)],
                              capture_output=True, timeout=160)
        (work / "run.log").write_bytes(proc.stdout + proc.stderr)
        assert proc.returncode == 0 and proc.stdout.strip().startswith(b"{"), (proc.stdout + proc.stderr)[:1100]
        result = json.loads(proc.stdout)
    finally:
        subprocess.run(cmd + ["close"], capture_output=True, timeout=60)
    assert not result["errors"] and len(result["positions"]) == 8
    result["screenshot"] = digest(out / ("dock-" + phase + ".png"))
    return result


def source(commit, slug):
    path = "docs/zh-cn/course/13-inference-deployment/" + slug + ".md"
    md = subprocess.check_output(["git", "show", commit + ":" + path], cwd=ROOT).decode()
    token = "gpu-samples.stderr" if slug == "benchmark" else "--enable-request-id-headers"
    block, = [x for x in re.findall(r"^\x60{3}bash\n(.*?)^\x60{3}", md, re.M|re.S) if token in x]
    return block.strip()


def simulate(bash, slug, block):
    service = slug == "model-service"
    old = "labs/runs/model-service/service-01/.venv/bin/vllm" if service else "nvidia-smi"
    assert block.count(old) == 1
    fake = "fixture() { printf 'out\\n'; printf 'err\\n' >&2; }\n"
    code = fake + block.replace(old, "fixture")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "labs/runs"
        (folder / "model-service/service-01").mkdir(parents=True)
        (folder / "model-benchmark").mkdir()
        run = lambda: subprocess.run([bash, "--noprofile", "--norc", "-c", code], cwd=tmp,
                                     capture_output=True, timeout=15)
        r = run()
        files = {p.name: p.read_text("utf8") for p in folder.rglob("*") if p.is_file()}
        assert r.returncode == 0
        correct = {"server-01.log": "out\nerr\n"} if service else {
            "gpu-samples.txt": "out\n", "gpu-samples.stderr": "err\n"}
        if files == correct:
            assert run().returncode != 0
            assert files == {p.name: p.read_text("utf8") for p in folder.rglob("*") if p.is_file()}
        return dict(logs=files, correct=correct == files, stdout=r.stdout.decode(), stderr=r.stderr.decode())


if __name__ == "__main__":
    assert __debug__
    cli, bash, phase = sys.argv[1:]
    assert phase in ("before", "after")
    after = phase == "after"
    build = "part13-dock" if after else "part13-network"
    commit = read(HERE / (build + "-build.json"))["commit"]
    data = browser(cli, after)
    for item in data["results"]:
        slug = item["slug"]
        expected = source(commit, slug)
        copied = item.pop("actual").strip()
        assert copied == (expected if after else re.sub(r"^ *> ", "", expected, flags=re.M))
        item.update(source=expected, copied=copied, shell=simulate(bash, slug, copied))
        assert item["shell"]["correct"] == after
    for p in data["positions"]:
        assert p["fits"] and p["reachable"] and not p["menuHit"], p
        assert p["overlap"] == (not after and p["width"] <= 768), p
        assert p["inNav"] == (after and p["width"] < 960), p
    data.update(commit=commit, browser=digest(JS),
                scope="浏览器实际点复制，用页面内替身接收文本。Git Bash 仅用固定输出函数代替两个外部程序，无模型或设备采样。")
    write(HERE / ("part13-copy-" + phase + ".json"), data)
    print(data["positions"], data["results"])
