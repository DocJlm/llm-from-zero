from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
OUT = LAB / "results/data-stage-v1"
assert not OUT.exists()
OUT.mkdir(parents=True)
sources = [
    "contract-v1.json", "data/parents-v1.json", "source-lock-v1.json",
    "task_v1.py", "prepare_v1.py", "audit_data_v1.py", "test_task_v1.py",
]
before = [{"path": (LAB / p).relative_to(ROOT).as_posix(),
           "bytes": (LAB / p).stat().st_size,
           "sha256": hashlib.sha256((LAB / p).read_bytes()).hexdigest()} for p in sources]
(OUT / "before-execution-sources.json").write_text(json.dumps(before, indent=2) + "\n", encoding="utf-8")
commands = [
    ("checks", [str(LAB / "test_task_v1.py")], 0),
    ("prepare", [str(LAB / "prepare_v1.py"), "--output", str(OUT / "prepared")], 0),
    ("independent", [str(LAB / "audit_data_v1.py"), "--prepared", str(OUT / "prepared"), "--output", str(OUT / "independent.json")], 0),
    ("existing-refusal", [str(LAB / "prepare_v1.py"), "--output", str(OUT / "prepared")], 1),
]
results = []
for name, args, expected in commands:
    argv = [sys.executable, "-B", "-X", "utf8", *args]
    start = time.perf_counter()
    process = subprocess.run(argv, cwd=ROOT, capture_output=True)
    (OUT / (name + ".stdout")).write_bytes(process.stdout)
    (OUT / (name + ".stderr")).write_bytes(process.stderr)
    results.append({"name": name, "argv": argv, "expected_exit": expected,
                    "exit_code": process.returncode, "seconds": time.perf_counter() - start})
    (OUT / "commands.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if process.returncode != expected:
        break
passed = len(results) == 4 and all(r["exit_code"] == r["expected_exit"] for r in results)
unchanged = all(hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest() == r["sha256"] for r in before)
report = {"passed": passed and unchanged, "commands": results, "sources_unchanged": unchanged,
          "model_executed": False, "new_optimizer_updates": 0}
(OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"passed": report["passed"], "exit_codes": [r["exit_code"] for r in results],
                  "results": OUT.relative_to(ROOT).as_posix()}))
raise SystemExit(0 if report["passed"] else 1)
