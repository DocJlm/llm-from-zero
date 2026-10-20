"""Separate controller process used to test owner disappearance and job cleanup."""
import argparse
from pathlib import Path
import sys
from bounded_process_v1 import run_bounded
from common_v1 import LAB

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(args.output).resolve()
    command = [sys.executable, "-X", "utf8", str(LAB / "controller_fixture_v1.py"), "tree", "--output", str(root / "markers")]
    run_bounded(command, root / "launch", timeout_seconds=30)
