"""Check review output identity, different cwd, and non-overwriting behavior."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"
SCRIPT = ROOT / "research/distillation-independent-review-check.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    saved_path = READING / "distillation-independent-review-results-final.json"
    saved = json.loads(saved_path.read_text(encoding="utf-8"))
    first = json.loads((READING / "distillation-independent-review-results.json").read_text(encoding="utf-8"))
    first.pop("script_sha256")
    final_comparison = dict(saved)
    final_comparison.pop("script_sha256")
    assert first == final_comparison, "Diagnostic detach edit altered numerical outputs"
    with tempfile.TemporaryDirectory(prefix="distillation-independent-review-tmp-", dir=READING) as name:
        directory = Path(name).resolve()
        assert directory.is_relative_to(READING.resolve())
        assert directory.name.startswith("distillation-independent-review-tmp-")
        command = [sys.executable, "-B", "-X", "utf8", str(SCRIPT)]
        default = subprocess.run(command, cwd=directory, capture_output=True, text=True, encoding="utf-8", check=True)
        assert not default.stderr, default.stderr
        assert list(directory.iterdir()) == [], "Default run unexpectedly wrote output"
        output = directory / "review.json"
        full = subprocess.run(command + ["--output", str(output)], cwd=directory, capture_output=True, text=True, encoding="utf-8", check=True)
        assert not full.stderr, full.stderr
        assert json.loads(output.read_text(encoding="utf-8")) == saved
        before = sha(output)
        refusal = subprocess.run(command + ["--output", str(output)], cwd=directory, capture_output=True, text=True, encoding="utf-8")
        assert refusal.returncode != 0 and "Refuse to replace existing review" in refusal.stderr
        assert sha(output) == before
    report = {"passed": True, "script_sha256": sha(Path(__file__)),
              "review_script_sha256": sha(SCRIPT), "saved_report_sha256": sha(saved_path),
              "checks": {"initial_final_only_script_identity_differs": True, "default_writes_nothing": True,
                         "different_cwd_full_json_equal": True, "existing_output_refused_unchanged": True},
              "mechanical_revision": "Initial comparison scalar conversion warned about requires_grad; explicit detach added only in diagnostic error-to-number conversion. Exact old source and old report retained. All numerical results identical.",
              "scope": "Repeated only this small review's deterministic math. No model training, old author-script execution, old output writes or GPU."}
    path = READING / "distillation-independent-review-protocol.json"
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
