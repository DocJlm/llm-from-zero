"""Run fixed mechanism checks. Saving is explicit and never overwrites a run."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import time
import torch
from checks import run_checks

HERE = Path(__file__).resolve().parent
SOURCE_FILES = ("fixture.json", "mechanisms.py", "oracle.py", "checks.py", "run.py", "verify_saved.py", "report-contract.json", "README.md", "requirements.txt")


def identity(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="A NEW directory; omit to avoid writing results")
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        raise FileExistsError("Refusing to overwrite an existing output directory")
    fixture_bytes = (HERE / "fixture.json").read_bytes()
    fixture = json.loads(fixture_bytes)
    started = time.perf_counter()
    result = run_checks(fixture)
    result["provenance"] = {"python": platform.python_version(), "torch": torch.__version__,
                            "execution": "CPU float64; no training", "check_seconds": time.perf_counter() - started,
                            "sources": {name: identity((HERE / name).read_bytes()) for name in SOURCE_FILES}}
    if args.output is not None:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / "fixture.json").write_bytes(fixture_bytes)
        (args.output / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        files = {name: identity((args.output / name).read_bytes()) for name in ("fixture.json", "report.json")}
        (args.output / "sha256.json").write_text(json.dumps({"schema_version": 1, "files": files}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(result["checks"]),
                      "gradient_coordinates": sum(c["finite_difference_coordinates"] for c in result["training"]),
                      "max_gradient_error": max(c["finite_difference_max_error"] or 0 for c in result["training"]),
                      "output": str(args.output.resolve()) if args.output else None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
