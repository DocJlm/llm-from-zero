"""Compare V3.2 reader actions, independent CPU results, source locations and both builds."""
from importlib import import_module
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT, HERE, digest, read, write

STEM = "dsa-reader"
previous = import_module("history-state")
stage = previous.stage
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")
READING = ROOT / "research/reading"
LAB = "labs/14-deepseek-mechanisms/"


def sources(folder, mode):
    return import_module("nemotron-width").sources(
        folder, mode, prior="cf7f13ab87d13063ba10d553ee4759488b84d52a",
        stem=STEM, inherited=("nemotron-width", "history-state"), added_ids=(),
        added_papers=("paper-deepseek-v32",))


def position_check(cwd, cases=None):
    expected = read(READING / "dsa-history-20261211.json")["masking"]["cases"]
    assert {(r["position"], r["budget"]) for r in expected} == {
        (p, k) for p in range(4) for k in range(1, 5)}
    outputs = {}
    for row in expected:
        position, budget = row["position"], row["budget"]
        args = [LAB+"dsa_positions.py", "--position", str(position), "--budget", str(budget)]
        for decode in (False, True):
            actual = previous.command(cwd, args + (["--decode"] if decode else []))
            assert actual["slots"] == row["visible"] + [None] * (0 if decode else row["masked_slots"])
            assert actual["mode"] == ("decode" if decode else "prefill")
            assert (actual["position"], actual["budget"]) == (position, budget)
            for head, target in zip(actual["weights"], row["weights"], strict=True):
                assert len(head) == len(target) == 4 and math.dist(head, target) < 1e-14
                assert abs(sum(head) - 1) < 1e-14
                assert all(head[i] == 0. for i in range(4) if i not in row["visible"])
            outputs[position, budget, decode] = actual
    if cases is not None:
        assert len(cases) == len(outputs) == 32
        for sample in cases:
            key = sample["position"], sample["budget"], sample["decode"]
            actual = outputs.pop(key)
            assert sample["slots"] == actual["slots"]
            for displayed, target in zip(sample["weights"], zip(*actual["weights"]), strict=True):
                for (value, label), number in zip(displayed, target, strict=True):
                    assert abs(value - number) < 1e-14 and label == f"{number:.4f}"
        assert not outputs
    return dict(combinations=32, head_weights=256,
                oracle=digest(READING / "dsa-history-20261211.json"))


def gradients(cwd):
    expected = read(READING / "dsa-grpo-20261211.json")
    args = [LAB+"policy_ratio.py"]
    base = previous.command(cwd, args)
    lower = previous.command(cwd, args+["--threshold", "0.1"])
    assert base["kl"] == lower["kl"]
    distances = {}
    assert set(base["kl"]) == {"exact", "detached", "equation_7"}
    for name, row in base["kl"].items():
        target = expected["single_prefix"][name]
        assert abs(target["value"] - row["value"]) < 1e-14
        distances[name] = math.dist(target["gradient"], row["gradient"])
        assert distances[name] < 1e-9
    for row, target in zip(base["masks"], expected["masks"]["rows"], strict=True):
        assert all(row[field] == target[field] for field in ("response", "advantage", "mask"))
        assert abs(row["log_mean"] - target["log_mean"]) < 1e-14
    masks = [[r["mask"] for r in report["masks"]] for report in (base, lower)]
    assert masks == [[0, 1, 1, 1], [0, 0, 1, 1]]
    return dict(gradient_l2_errors=distances, masks=masks, oracle=digest(READING / "dsa-grpo-20261211.json"))


def messages(cwd):
    code = "research/reading/dsa-messages-20261211.py"
    command = [sys.executable, "-I", "-S", "-B", "-X", "utf8"]
    assert not (cwd / ".references").exists()
    subprocess.run(command + [code], cwd=cwd, stdout=subprocess.DEVNULL, check=True)
    result = (cwd / code).with_suffix(".json")
    reference = READING / result.name
    assert result.read_bytes() == reference.read_bytes()
    result.unlink()
    offline = """import runpy, sys, urllib.request
def offline(*args, **kwargs):
    raise RuntimeError("unexpected network request")
urllib.request.urlopen = offline
runpy.run_path(sys.argv[1], run_name="__main__")
"""
    subprocess.run(command + ["-c", offline, code], cwd=cwd, stdout=subprocess.DEVNULL, check=True)
    assert result.read_bytes() == reference.read_bytes()
    inputs = {p.name: digest(p) for p in (cwd / ".references").rglob("*") if p.is_file()}
    manifest = read(cwd / "research/manifests/dsa-messages-20261211.json")
    assert inputs == {entry["name"]: entry["sha256"] for entry in manifest["files"]}
    return dict(inputs=inputs, receipt=digest(result), offline=True)


def downloads(work, cases=None):
    with TemporaryDirectory() as temp:
        cwd, archive = import_module("probe-storage").unpack(work, Path(temp).resolve(), STEM, STEM)
        return dict(archive=archive, positions=position_check(cwd, cases),
                    training=gradients(cwd), template=messages(cwd))


def browser(cli, port, mode):
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    template = HERE / (STEM + ".js")
    config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", work=work.as_posix())
    script = work / "run.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__", json.dumps(config)), "utf8")
    ui = import_module("kimi-sparse").exercise(cli, script)
    assert [r["width"] for r in ui["layouts"]] == [320, 390, 1280] and len(ui["routes"]) == 6
    ui["downloads"] = downloads(work, ui["cases"])
    ui["script"] = digest(template)
    ui["screenshots"] = {str(w): digest(work / f"slots-{w}.png") for w in (320, 390, 1280)}
    if mode == "staged":
        ordinary = read(HERE / (STEM+"-ordinary-browser.json"))
        for field in ("script", "routes", "cases", "downloads"):
            assert ui[field] == ordinary[field]
    write(HERE / (STEM + "-" + mode + "-browser.json"), ui)
    print(mode, len(ui["cases"]), [(r["width"], r["after"] - r["before"]) for r in ui["layouts"]], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action = sys.argv[1]
    if action == "bind":
        import_module("smol-views").bind(STEM, STEM)
    elif action == "stage":
        stage.build()
    elif action == "browser":
        browser(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif action == "sources":
        print(sources(Path(sys.argv[2]), sys.argv[3]))
    elif action == "replay":
        print(downloads(ROOT / "docs/public/labs/dsa-reader"))
    else:
        raise ValueError(action)
