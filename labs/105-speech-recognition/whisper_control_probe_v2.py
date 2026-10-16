"""Add explicit timestamp-mode fixtures to the preserved B2 v1 control probe."""
import argparse
import importlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
from unittest.mock import patch

import torch
import whisper_control_probe as base


class FlagCheckedReplay(base.ScriptedDecodeSource):
    def decode(self, segment, options):
        result = super().decode(segment, options)
        self.calls[-1]["options"]["without_timestamps"] = options.without_timestamps
        return result


def run(output):
    if output.exists():
        raise FileExistsError("Preserve both versions; choose a new output directory")
    manifest = json.loads(base.MANIFEST.read_text(encoding="utf-8"))
    for record in manifest["files"]:
        actual = base.identity(base.ROOT / record["local_path"])
        if actual["bytes"] != record["bytes"] or actual["sha256"] != record["sha256"]:
            raise ValueError("Fixed upstream identity changed: " + record["name"])
    versions = {n: importlib.metadata.version(n) for n in
                ["torch", "numpy", "tiktoken", "numba", "llvmlite", "regex", "more-itertools", "tqdm"]}
    expected = {"torch": "2.9.1+cpu", "numpy": "2.3.5", "tiktoken": "0.12.0", "numba": "0.62.1",
                "llvmlite": "0.45.1", "regex": "2026.9.29", "more-itertools": "10.8.0", "tqdm": "4.70.1"}
    if versions != expected:
        raise RuntimeError("Runtime differs from frozen B2 condition")
    torch.set_num_threads(1)
    sys.path.insert(0, str(base.SOURCE))
    import whisper
    module = importlib.import_module("whisper.transcribe")
    if Path(module.__file__).resolve() != (base.SOURCE / "whisper/transcribe.py").resolve():
        raise RuntimeError("Imported a different original transcribe function")
    tk = whisper.tokenizer.get_tokenizer(True, num_languages=99, language="zh", task="transcribe")
    scenarios = base.make_scenarios(tk)
    timestamp_cases = {"L07", "L08", "L09", "L14"}
    for scenario in scenarios:
        scenario["options"]["without_timestamps"] = scenario["id"] not in timestamp_cases
    output.mkdir(parents=True)
    base.write_json(output / "authored-scenarios.json", scenarios)
    results = []
    try:
        with patch.object(base, "ScriptedDecodeSource", FlagCheckedReplay):
            for scenario in scenarios:
                results.append(base.run_scenario(scenario, module, whisper))
    except Exception as error:
        base.write_json(output / "interrupted.json", {"completed_scenarios": results,
                        "failed_scenario": scenario["id"], "error_type": type(error).__name__,
                        "error": str(error)})
        raise
    base.write_json(output / "control-traces.json", results)
    checks = base.evaluate(results, tk)
    modes = []
    for scenario, result in zip(scenarios, results):
        requested = scenario["options"]["without_timestamps"]
        observed = [c["options"]["without_timestamps"] for c in result["decode_calls"]]
        has_timestamp = any(t >= tk.timestamp_begin for r in scenario["replies"] for t in r["tokens"])
        modes.append({"id": scenario["id"], "requested_without_timestamps": requested,
                      "observed": observed, "has_authored_timestamp": has_timestamp})
    checks.append({"id": "L16", "passed": all(
        all(v == m["requested_without_timestamps"] for v in m["observed"])
        and m["requested_without_timestamps"] != m["has_authored_timestamp"] for m in modes)
        and sum(not m["requested_without_timestamps"] for m in modes) == 4,
        "observed": modes})
    report = {
        "kind": "original_Whisper_control_with_explicit_timestamp_mode_author_fixtures",
        "environment": {"python": platform.python_version(), "packages": versions,
                        "device": "cpu", "torch_threads": 1},
        "source_manifest": base.identity(base.MANIFEST),
        "implementation": [base.identity(base.HERE / name) for name in
                           ["WHISPER_CONTROL_SPEC_V1.md", "WHISPER_CONTROL_SPEC_V2.md",
                            "whisper_control_probe.py", "whisper_control_probe_v2.py"]],
        "prior_run": base.identity(base.HERE / "results/whisper-control-v1/report.json"),
        "imported_function_source": str(module.__file__),
        "substitutions": ["author counter matrix replaces waveform/log-Mel",
                          "bounded author replies replace neural decoding",
                          "test-harness subclass records explicit timestamp mode"],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "scenario_count": len(results), "decode_callback_count": sum(len(r["decode_calls"]) for r in results),
        "warnings": [w for r in results for w in r["warnings"]],
        "artifacts": [base.identity(p) for p in sorted(output.iterdir())],
        "not_run": ["neural ASR", "model loading/weights", "real acoustic frontend", "training",
                    "language detection", "word timestamps/attention", "hallucination_silence branches",
                    "GPU", "listening", "performance benchmark", "native decoder generation of replay tokens"],
        "adversarial_fixture": "L14 deliberately violates ordinary timestamp advance; cleanup branch only",
    }
    base.write_json(output / "report.json", report)
    print(json.dumps({k: report[k] for k in
                      ["passed", "total", "scenario_count", "decode_callback_count", "warnings"]}))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=base.HERE / "results/whisper-control-v2")
    run(parser.parse_args().output.resolve())
