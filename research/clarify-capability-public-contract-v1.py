"""Correct an overbroad metadata label without changing data or numerical settings."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/"labs/122-capability-project"
INTAKE = ROOT/"research/capability-project-public-intake-v1"
OUT = LAB/"results/public-foundations-v2"
SOURCE = LAB/"public-contract-v1.json"
assert not OUT.exists()
before = SOURCE.read_bytes()
with (INTAKE/"public-contract-before-wording.json").open("xb") as f:
    f.write(before)
value = json.loads(before)
assert value["dependency_change"].pop("scientific_conditions_changed") is False
value["dependency_change"].update({
    "data_model_revision_and_hyperparameters_changed": False,
    "implementation_environment_changed": True,
    "checkpoint_format_differs_from_peft_design": True,
})
SOURCE.write_bytes((json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode())
OUT.mkdir()
record = {"scope": "metadata wording correction; software implementation changed, data/model revision/hyperparameters did not",
          "before_sha256": hashlib.sha256(before).hexdigest(),
          "after_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          "no_pretrained_results_seen": True, "no_production_algorithm_changed": True}
(INTAKE/"runtime-decision.json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
tokenizer = ROOT/".references/capability-project-public-v1/tokenizer"
commands = [
    ("prepare", [LAB/"public_protocol_v1.py", "--tokenizer", tokenizer,
                 "--source", LAB/"results/data-stage-v1/prepared", "--output", OUT/"prepared"], 0),
    ("independent", [LAB/"audit_public_tokens_v1.py", "--tokenizer", tokenizer,
                    "--prepared", OUT/"prepared", "--output", OUT/"independent.json"], 0),
    ("existing-refusal", [LAB/"public_protocol_v1.py", "--tokenizer", tokenizer,
                         "--source", LAB/"results/data-stage-v1/prepared", "--output", OUT/"prepared"], 1),
]
sources = [{"path": p.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
           for p in [LAB/name for name in ["public-contract-v1.json", "public_protocol_v1.py",
                                            "audit_public_tokens_v1.py", "public-source-lock-v1.json", "task_v1.py"]]]
(OUT/"before-execution-sources.json").write_text(json.dumps(sources, indent=2)+"\n", encoding="utf-8")
results = []
for name, args, expected in commands:
    argv = [str(ROOT/".venv-dense/Scripts/python.exe"), "-B", "-X", "utf8", *map(str, args)]
    start = time.perf_counter()
    with (OUT/(name+".stdout")).open("xb") as stdout, (OUT/(name+".stderr")).open("xb") as stderr:
        process = subprocess.run(argv, stdout=stdout, stderr=stderr, cwd=ROOT)
    results.append({"name": name, "argv": argv, "exit_code": process.returncode,
                    "expected_exit": expected, "seconds": time.perf_counter()-start})
    (OUT/"commands.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(results[-1]), flush=True)
    if process.returncode != expected:
        raise RuntimeError("metadata-correction preparation failed")
old = LAB/"results/public-foundations-v1/prepared"
same_files = []
for file in old.iterdir():
    if file.name != "manifest.json":
        assert file.read_bytes() == (OUT/"prepared"/file.name).read_bytes(), file.name
        same_files.append(file.name)
old_manifest = json.loads((old/"manifest.json").read_bytes())
new_manifest = json.loads((OUT/"prepared/manifest.json").read_bytes())
expected = json.loads(json.dumps(old_manifest))
expected["sources"]["public-contract-v1.json"] = record["after_sha256"]
assert new_manifest == expected
assert all(hashlib.sha256((ROOT/r["path"]).read_bytes()).hexdigest() == r["sha256"] for r in sources)
(OUT/"report.json").write_text(json.dumps({
    "passed": True, "commands": results, "unchanged_payload_files": sorted(same_files),
    "only_manifest_change": "public-contract-v1.json source SHA after accurate wording",
    "nine_foundation_tests": "prior v1 tests retained; numerical code and settings unchanged, not rerun",
    "model_weights_downloaded": False, "optimizer_updates": 0,
}, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"passed": True, "identical_payload_files": len(same_files), "model_execution": False}))
