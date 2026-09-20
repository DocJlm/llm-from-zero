"""Read-only inherited Llama audit; writes only a fresh llama-resume-* directory."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args()
    out = args.output_dir.resolve()
    allowed = (ROOT / "research/reading").resolve()
    if out.parent != allowed or not out.name.startswith("llama-resume-"):
        raise ValueError("output must be a fresh direct research/reading/llama-resume-* directory")
    out.mkdir(exist_ok=False)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    freeze_path = ROOT / "research/reading/llama-family-freeze.json"
    freeze = read_json(freeze_path)
    frozen = []
    for row in freeze["files"]:
        path = ROOT / row["path"]
        actual = sha(path) if path.is_file() else None
        frozen.append({"path": row["path"], "expected": row["sha256"],
                       "actual": actual, "match": actual == row["sha256"],
                       "size_match": path.is_file() and path.stat().st_size == row["bytes"]})
    ledger = [json.loads(line) for line in
              (ROOT / "research/reading/llama-family-source-records.jsonl").read_text(encoding="utf-8").splitlines() if line]
    sources = []
    for row in ledger:
        path = ROOT / row["source_path"]
        actual = sha(path) if path.is_file() else None
        sources.append({"path": row["source_path"], "expected": row["sha256"],
                        "actual": actual, "match": actual == row["sha256"],
                        "inherited_status": row["status"]})
    labs = []
    preserved = []
    for lab_name, current_name in [("45-llama-supervision", "reference-v2.json"),
                                   ("46-llama-routing", "reference.json")]:
        lab = ROOT / "labs" / lab_name
        original_results = {str(p.relative_to(ROOT)): sha(p) for p in sorted((lab / "results").glob("*.json"))}
        before = {str(p.relative_to(ROOT)): sha(p) for p in sorted(lab.glob("*.py"))}
        report = out / f"{lab_name}.json"
        checks = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab / "checks.py")],
                                cwd=out, env=env, text=True, capture_output=True, encoding="utf-8")
        (out / f"{lab_name}-checks.txt").write_text(checks.stdout + checks.stderr, encoding="utf-8")
        command = [sys.executable, "-B", "-X", "utf8", str(lab / "run_lab.py"), "--output", str(report)]
        run = subprocess.run(command, cwd=out, env=env, text=True, capture_output=True, encoding="utf-8")
        (out / f"{lab_name}-run.txt").write_text(run.stdout + run.stderr, encoding="utf-8")
        if run.returncode:
            raise RuntimeError(run.stderr)
        digest = sha(report)
        refusal = subprocess.run(command, cwd=out, env=env, text=True, capture_output=True, encoding="utf-8")
        (out / f"{lab_name}-refusal.txt").write_text(refusal.stdout + refusal.stderr, encoding="utf-8")
        current = lab / "results" / current_name
        actual, expected = read_json(report), read_json(current)
        labs.append({"lab": lab_name, "cwd": str(out.relative_to(ROOT)),
                     "checks_returncode": checks.returncode,
                     "report_returncode": run.returncode,
                     "current_reference": str(current.relative_to(ROOT)),
                     "all_report_fields_equal": actual == expected,
                     "full_report_bytes_equal": report.read_bytes() == current.read_bytes(),
                     "report_sha256": digest,
                     "overwrite_returncode": refusal.returncode,
                     "overwrite_raised_FileExistsError": "FileExistsError" in refusal.stderr,
                     "refused_report_unchanged": digest == sha(report),
                     "code_unchanged": all(sha(ROOT / p) == h for p, h in before.items()),
                     "sources_json_present": (lab / "sources.json").is_file()})
        for p, h in original_results.items():
            preserved.append({"path": p, "sha256": h, "unchanged": sha(ROOT / p) == h})
    versions = {}
    for path in sorted((ROOT / "labs/45-llama-supervision/results").glob("*.json")):
        data = read_json(path)
        versions[path.name] = {"sha256": sha(path), "has_ghost_attention_format": "ghost_attention_format" in data,
                               "ghost_attention_format": data.get("ghost_attention_format"),
                               "code_sha256": data.get("code_sha256"),
                               "supervision": data.get("supervision")}
    result = {"scope": "Own mechanical recheck; inherited reading statuses are not new reading claims.",
              "python": sys.version, "freeze_sha256": sha(freeze_path),
              "frozen_files": frozen, "all_frozen_files_match": all(r["match"] and r["size_match"] for r in frozen),
              "source_files": sources, "all_source_files_match": all(r["match"] for r in sources),
              "inherited_status_counts": dict(collections.Counter(r["status"] for r in ledger)),
              "labs": labs, "preserved_results": preserved, "lab45_versions": versions}
    (out / "audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"frozen_files": len(frozen), "all_frozen_files_match": result["all_frozen_files_match"],
                      "sources": len(sources), "all_source_files_match": result["all_source_files_match"],
                      "labs": labs, "results_preserved": all(p["unchanged"] for p in preserved)}, ensure_ascii=False, indent=2))
    assert result["all_frozen_files_match"] and result["all_source_files_match"]
    assert all(p["unchanged"] for p in preserved)
    assert all(l["checks_returncode"] == 0 and l["all_report_fields_equal"] and l["full_report_bytes_equal"]
               and l["overwrite_returncode"] != 0 and l["overwrite_raised_FileExistsError"]
               and l["refused_report_unchanged"] and l["code_unchanged"] for l in labs)


if __name__ == "__main__":
    main()
