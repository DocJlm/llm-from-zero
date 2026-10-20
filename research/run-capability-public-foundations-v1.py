from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
OUT = LAB / "results/public-foundations-v1"
TOKENIZER = ROOT / ".references/capability-project-public-v1/tokenizer"
PYTHON = ROOT / ".venv-dense/Scripts/python.exe"
assert not OUT.exists()
OUT.mkdir(parents=True)
names = ["public_protocol_v1.py", "public_model_v1.py", "public_steps_v1.py",
         "test_public_foundations_v1.py", "audit_public_tokens_v1.py",
         "public-contract-v1.json", "public-source-lock-v1.json", "contract-v1.json", "task_v1.py"]
sources = [{"path": (LAB/name).relative_to(ROOT).as_posix(),
            "sha256": hashlib.sha256((LAB/name).read_bytes()).hexdigest()} for name in names]
(OUT/"before-execution-sources.json").write_text(json.dumps(sources, indent=2)+"\n", encoding="utf-8")
commands = [
    ("checks", [LAB/"test_public_foundations_v1.py"], 0),
    ("prepare", [LAB/"public_protocol_v1.py", "--tokenizer", TOKENIZER,
                 "--source", LAB/"results/data-stage-v1/prepared", "--output", OUT/"prepared"], 0),
    ("independent", [LAB/"audit_public_tokens_v1.py", "--tokenizer", TOKENIZER,
                    "--prepared", OUT/"prepared", "--output", OUT/"independent.json"], 0),
    ("existing-refusal", [LAB/"public_protocol_v1.py", "--tokenizer", TOKENIZER,
                         "--source", LAB/"results/data-stage-v1/prepared", "--output", OUT/"prepared"], 1),
]
results = []
for name, args, expected in commands:
    argv = [str(PYTHON), "-B", "-X", "utf8", *map(str, args)]
    start = time.perf_counter()
    with (OUT/(name+".stdout")).open("xb") as stdout, (OUT/(name+".stderr")).open("xb") as stderr:
        process = subprocess.run(argv, stdout=stdout, stderr=stderr, cwd=ROOT)
    results.append({"name": name, "argv": argv, "exit_code": process.returncode,
                    "expected_exit": expected, "seconds": time.perf_counter()-start})
    (OUT/"commands.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(results[-1]), flush=True)
    if process.returncode != expected:
        break
unchanged = all(hashlib.sha256((ROOT/r["path"]).read_bytes()).hexdigest() == r["sha256"] for r in sources)
passed = len(results) == 4 and all(c["exit_code"] == c["expected_exit"] for c in results) and unchanged
record = {"passed": passed, "commands": results, "sources_unchanged": unchanged,
          "pretrained_weights_downloaded": False, "pretrained_model_executed": False,
          "model_check_scope": "meta-only full shapes and randomly initialized tiny Qwen3, CPU gradients only",
          "optimizer_updates": 0, "real_ddp_or_cuda_executed": False}
(OUT/"report.json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"passed": passed, "exit_codes": [c["exit_code"] for c in results]}), flush=True)
raise SystemExit(0 if passed else 1)
