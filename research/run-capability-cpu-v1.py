"""Execute exactly the frozen CPU budget, stopping on the first command failure."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
OUT = LAB / "results/cpu-stage-v1"
PYTHON = ROOT / ".venv-dense/Scripts/python.exe"
assert not OUT.exists()
OUT.mkdir(parents=True)
sources = [
    "cpu-contract-v1.json", "cpu_model_v1.py", "cpu_train_v1.py", "test_cpu_v1.py",
    "task_v1.py", "contract-v1.json", "source-lock-v1.json",
]
before = [{"path": (LAB / name).relative_to(ROOT).as_posix(),
           "sha256": hashlib.sha256((LAB / name).read_bytes()).hexdigest()} for name in sources]
(OUT / "before-execution-sources.json").write_text(json.dumps(before, indent=2) + "\n", encoding="utf-8")
commands = []


def command(name, args):
    argv = [str(PYTHON), "-B", "-X", "utf8", *map(str, args)]
    start = time.perf_counter()
    with (OUT / (name + ".stdout")).open("xb") as stdout, (OUT / (name + ".stderr")).open("xb") as stderr:
        process = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr)
    commands.append({"name": name, "argv": argv, "exit_code": process.returncode,
                     "seconds": time.perf_counter()-start})
    (OUT / "commands.json").write_text(json.dumps(commands, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"command": name, "exit_code": process.returncode,
                      "seconds": commands[-1]["seconds"]}), flush=True)
    if process.returncode:
        raise RuntimeError("command failed: " + name)


def latest(name):
    report = json.loads((OUT / name / "run.json").read_bytes())
    checkpoint = report["checkpoints"][-1]
    return OUT / name / checkpoint["path"], checkpoint["sha256"]


try:
    command("preflight", [LAB / "test_cpu_v1.py"])
    common = [LAB / "cpu_train_v1.py", "--prepared", LAB / "results/data-stage-v1/prepared"]
    command("base", [*common, "--output", OUT / "base", "--method", "base", "--seed", 1708001])
    base, base_sha = latest("base")
    for method in ["full", "lora"]:
        for seed in [17081, 17082, 17083]:
            name = f"{method}-{seed}"
            command(name, [*common, "--output", OUT / name, "--method", method, "--seed", seed,
                           "--base", base, "--base-sha", base_sha])
    command("prefix", [*common, "--output", OUT / "prefix", "--method", "full", "--seed", 17081,
                        "--base", base, "--base-sha", base_sha, "--until", 5])
    prefix, prefix_sha = latest("prefix")
    command("resumed", [*common, "--output", OUT / "resumed", "--method", "full", "--seed", 17081,
                         "--base", base, "--base-sha", base_sha, "--resume", prefix, "--resume-sha", prefix_sha])
    runs = [json.loads((OUT / c["name"] / "run.json").read_bytes()) for c in commands if c["name"] != "preflight"]
    updates = sum(r["actual_optimizer_updates"] for r in runs)
    assert updates == 148
    assert all(hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest() == r["sha256"] for r in before)
    report = {
        "passed": True, "commands": commands, "actual_optimizer_updates": updates,
        "sample_presentations": sum(r["actual_sample_presentations"] for r in runs),
        "target_presentations": sum(r["actual_target_presentations"] for r in runs),
        "preflight_tests": 6, "preflight_optimizer_updates": 0,
        "preflight_backward_calls": 4, "sources_unchanged": True,
        "resume_equality_audit": "pending", "generation_scoring": "pending",
    }
except Exception as error:
    report = {"passed": False, "commands": commands, "error": repr(error),
              "scope": "preserve completed attempts and stop; do not restart automatically"}
    (OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    raise
(OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"passed": True, "updates": updates, "sample_presentations": report["sample_presentations"],
                  "target_presentations": report["target_presentations"]}), flush=True)
