"""Author-control missing-result run; no model is constructed or called."""
import argparse
from pathlib import Path
import sys
from common_v1 import LAB, checked_imports, read
from bounded_process_v1 import run_bounded

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)
    args = parser.parse_args()
    request = read(args.request)
    checked_imports()
    from workspace_asr_v1 import ASRWorkspace
    with ASRWorkspace(request["workspace"], writable=True) as app:
        app.start_model(request["attempt_id"], request["settings"], "authored_control", request["operation_id"])
    output = Path(request["trace_dir"]).parent
    command = [sys.executable, "-X", "utf8", str(LAB / "controller_fixture_v1.py"), "tree", "--output", str(output / "markers")]
    run_bounded(command, output / "launch", timeout_seconds=30)
