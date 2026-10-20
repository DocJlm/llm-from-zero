"""Instrument the unchanged Lab114 execute path inside the owned process tree."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import time
import traceback

from common_v1 import canonical, checked_imports, read, write


def run(request):
    checked_imports()
    import model_cli_v3 as original
    output = Path(request["trace_dir"])
    output.mkdir(parents=True, exist_ok=False)
    events = []

    def event(phase, state, **extra):
        item = dict(phase=phase, state=state, monotonic_ns=time.perf_counter_ns(), utc_ns=time.time_ns(), **extra)
        events.append(item)
        with (output / "phases.jsonl").open("ab") as stream:
            stream.write(canonical(item) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())

    @contextmanager
    def phase(name):
        start = time.perf_counter()
        event(name, "started")
        try:
            yield
        except BaseException as exc:
            event(name, "failed", seconds=time.perf_counter() - start,
                  error_type=type(exc).__name__, error_code=getattr(exc, "code", None))
            raise
        else:
            event(name, "returned", seconds=time.perf_counter() - start)

    class TimedWorkspace(original.ModelWorkspace):
        def start_model(self, *args, **kwargs):
            with phase("durable_model_start"):
                return super().start_model(*args, **kwargs)

        def model_input(self, *args, **kwargs):
            with phase("current_source_read"):
                return super().model_input(*args, **kwargs)

        def finish_model(self, *args, **kwargs):
            with phase("mechanical_check_and_archive"):
                return super().finish_model(*args, **kwargs)

    class TimedAdapter(original.QwenAdapter):
        def __init__(self, *args, **kwargs):
            with phase("processor_construct"):
                super().__init__(*args, **kwargs)

        def preprocess(self, *args, **kwargs):
            with phase("processor_preprocess"):
                return super().preprocess(*args, **kwargs)

        def generate(self, *args, **kwargs):
            with phase("weight_check_load_generate"):
                if self.settings["dtype"] == "bfloat16" and self.settings["device"].startswith("cuda:"):
                    from evidence_v1 import need
                    need(self.torch.cuda.is_available(), "device_unavailable")
                    with self.torch.cuda.device(self.settings["device"]):
                        need(self.torch.cuda.is_bf16_supported(), "bf16_unavailable")
                return super().generate(*args, **kwargs)

    original.ModelWorkspace, original.QwenAdapter = TimedWorkspace, TimedAdapter
    try:
        result = original.execute(request["workspace"], request["attempt_id"], request["model_dir"],
                                  request["settings"], request["operation_id"])
        write(output / "worker-result.json", result)
        print(canonical(result).decode(), flush=True)
        return 0 if result.get("action") == "existing_operation_no_execution" or result.get("receipt", {}).get("result", {}).get("state") == "candidate_passed" else 3
    except Exception as exc:
        result = {"error_type": type(exc).__name__, "error": str(exc), "traceback": traceback.format_exc()}
        write(output / "worker-error.json", result)
        print(canonical(result).decode(), flush=True)
        return 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    args = parser.parse_args()
    raise SystemExit(run(read(args.request)))
