"""One CPU annotation, zero model calls: check native export and Unicode copy."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import traceback

from trace_export import ascii_temp_root, export_native_trace


def main():
    here = Path(__file__).resolve().parent
    output = here / "results/export-probe-v1"
    output.mkdir(parents=True, exist_ok=False)
    report = {"status": "running", "model_calls": 0, "backwards": 0, "optimizer_steps": 0,
              "profiler_contexts": 0, "started_utc": datetime.now(timezone.utc).isoformat()}
    try:
        ascii_temp_root()
        import torch
        report["torch"] = torch.__version__
        report["profiler_contexts"] = 1
        with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as profiler:
            with torch.profiler.record_function("ascii_export_probe"):
                pass
        report["trace"] = export_native_trace(profiler, output / "trace.json")
        trace = json.loads((output / "trace.json").read_bytes())
        report["probe_labels"] = sum(e.get("name") == "ascii_export_probe" and e.get("ph") == "X"
                                     for e in trace["traceEvents"])
        if report["probe_labels"] != 1:
            raise RuntimeError("expected exactly one probe annotation")
        report["status"] = "complete"
    except BaseException as error:
        report["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
        raise
    finally:
        report["sources"] = [
            {"file": name, "sha256": hashlib.sha256((here / name).read_bytes()).hexdigest()}
            for name in ("probe_export.py", "trace_export.py")]
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")


if __name__ == "__main__":
    main()
