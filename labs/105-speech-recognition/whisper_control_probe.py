"""Original Whisper control flow with explicit authored frontend/decoder substitutes.

No waveform, acoustic features, neural model, weights, or ASR measurements.
"""
import argparse
from contextlib import ExitStack
import hashlib
import importlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
from types import SimpleNamespace
from unittest.mock import patch
import warnings

import torch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MANIFEST = ROOT / "research/manifests/multimodal-asr-whisper-code-v1.json"
SOURCE = ROOT / ".references/multimodal-audio/whisper/code"


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
                    + "\n", encoding="utf-8")


def forbidden(*args, **kwargs):
    raise AssertionError("Neural/acoustic/word-alignment execution is outside B2")


class ScriptedDecodeSource:
    """Plain metadata and a bounded replay callback, not a neural network."""
    device = torch.device("cpu")
    is_multilingual = True
    num_languages = 99

    def __init__(self, scenario):
        self.scenario = scenario
        self.dims = SimpleNamespace(n_mels=80, n_audio_ctx=1500,
                                    n_text_ctx=scenario["n_text_ctx"])
        self.calls = []

    def decode(self, segment, options):
        index = len(self.calls)
        if index >= len(self.scenario["replies"]):
            raise AssertionError("Unplanned extra decode callback: " + self.scenario["id"])
        reply = self.scenario["replies"][index]
        record = {
            "call_index": index,
            "counter_window_start_frame": int(segment[0, 0].item()) - 1,
            "counter_valid_frames": int(torch.count_nonzero(segment[0]).item()),
            "padded_shape": list(segment.shape),
            "dtype": str(segment.dtype),
            "options": {key: getattr(options, key) for key in
                        ["temperature", "beam_size", "patience", "best_of", "prompt",
                         "language", "task", "fp16"]},
            "authored_reply": reply,
        }
        self.calls.append(record)
        return SimpleNamespace(**reply, temperature=options.temperature)

    detect_language = staticmethod(forbidden)


def make_scenarios(tk):
    def reply(text="看", *, tokens=None, comp=1., logp=-.3, ns=.1):
        return {"tokens": tk.encode(text) if tokens is None else tokens,
                "compression_ratio": comp, "avg_logprob": logp, "no_speech_prob": ns}

    def ts(index):
        return [tk.timestamp_begin + index]

    def seq(*parts):
        return [token for part in parts for token in (tk.encode(part) if isinstance(part, str) else part)]

    scenarios = []

    def add(name, frames, replies, *, n_text_ctx=448, **options):
        settings = {"verbose": None, "language": "zh", "task": "transcribe", "fp16": False,
                    "word_timestamps": False, "temperature": [0., .2]}
        settings.update(options)
        scenarios.append({"id": name, "origin": "author_script_not_audio_or_model_output",
                          "content_frames": frames, "n_text_ctx": n_text_ctx,
                          "options": settings, "replies": replies})

    add("L01", 1000, [reply("甲", comp=3), reply("乙", logp=-2), reply("丙")],
        temperature=[0., .2, .4], beam_size=5, patience=1., best_of=3)
    add("L02", 1000, [reply("甲", comp=3), reply("乙", comp=3)])
    add("L03", 1000, [reply(comp=3, logp=-1.1, ns=.9)])
    add("L04a", 1000, [reply(logp=-1., ns=.9)])
    add("L04b", 1000, [reply(logp=-.999, ns=.9)])
    add("L04c", 1000, [reply(logp=-1.1, ns=.6), reply(ns=.6)])
    add("L04d", 1000, [reply(comp=2.4)])
    add("L05a", 1000, [reply(comp=3, ns=.9)] * 2, logprob_threshold=None)
    add("L05b", 1000, [reply(comp=3, logp=-2, ns=.9)],
        compression_ratio_threshold=None, logprob_threshold=None, no_speech_threshold=None)
    add("L05c", 1000, [reply(logp=-2, ns=.9)] * 2, no_speech_threshold=None)
    add("L06", 6500, [reply("看"), reply("书"), reply("页")])
    add("L07", 6500, [reply(tokens=seq(ts(0), "看", ts(500))), reply("书"), reply("页")])
    add("L08", 4000, [reply(tokens=seq(ts(0), "看", ts(500), ts(500), "书")), reply("书")])
    add("L09", 4000, [reply(tokens=seq(ts(0), "看", ts(500), ts(500), "书", ts(1000))),
                       reply("页")])
    for suffix, previous, temperature in [("a", True, .5), ("b", True, .6), ("c", False, 0.)]:
        add("L10" + suffix, 4000, [reply("看"), reply("书")], initial_prompt="上下文",
            condition_on_previous_text=previous, temperature=temperature)
    unit = tk.encode(" a")
    if len(unit) != 1:
        raise AssertionError("Fixed L11 author unit is expected to have one token")
    for suffix, previous in [("a", True), ("b", False)]:
        add("L11" + suffix, 4000, [reply(tokens=unit * 12), reply("书")], n_text_ctx=20,
            initial_prompt="a", carry_initial_prompt=True, condition_on_previous_text=previous)
    for suffix, clips in [("a", "5,12,40,45"), ("b", "5,12,40")]:
        add("L12" + suffix, 6500, [reply("看"), reply("书")], clip_timestamps=clips)
    add("L13", 1000, [reply(tokens=[])])
    add("L14", 1000, [reply(tokens=seq(ts(0), "看", ts(0), ts(0), "书", ts(500)))])
    add("L15", 6500, [reply("看"), reply("忽略甲", comp=3),
                       reply("忽略乙", comp=3, logp=-2, ns=.9), reply("书")], temperature=[0., .6])
    assert len(scenarios) == 24
    return scenarios


def run_scenario(scenario, transcribe_module, whisper):
    model = ScriptedDecodeSource(scenario)
    frames = scenario["content_frames"]
    authored_mel = torch.zeros((80, frames + 3000), dtype=torch.float32)
    authored_mel[0, :frames] = torch.arange(1, frames + 1, dtype=torch.float32)
    audio_sentinel = object()
    frontend_calls = []

    def authored_frontend(audio, n_mels, *, padding):
        assert audio is audio_sentinel and n_mels == 80 and padding == 480000
        frontend_calls.append({"kind": "authored_counter_matrix_not_log_mel",
                               "shape": list(authored_mel.shape), "requested_padding_samples": padding})
        return authored_mel

    with ExitStack() as stack:
        stack.enter_context(patch.object(transcribe_module, "log_mel_spectrogram", authored_frontend))
        stack.enter_context(patch.object(transcribe_module, "add_word_timestamps", forbidden))
        for module, name in [(whisper, "load_model"), (whisper, "Whisper"), (whisper, "decode"),
                             (importlib.import_module("whisper.model"), "Whisper"),
                             (importlib.import_module("whisper.decoding"), "decode"),
                             (importlib.import_module("whisper.audio"), "log_mel_spectrogram")]:
            stack.enter_context(patch.object(module, name, forbidden))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = transcribe_module.transcribe(model, audio_sentinel, **scenario["options"])
    if len(frontend_calls) != 1 or len(model.calls) != len(scenario["replies"]):
        raise AssertionError("Frontend/decode call count differs from frozen schedule")
    return {"id": scenario["id"], "frontend_calls": frontend_calls,
            "decode_calls": model.calls, "output": result, "warnings": [str(w.message) for w in caught]}


def evaluate(results, tk):
    r = {item["id"]: item for item in results}
    checks = []

    def calls(name):
        return r[name]["decode_calls"]

    def out(name):
        return r[name]["output"]

    def starts(name):
        return [c["counter_window_start_frame"] for c in calls(name)]

    def valid(name):
        return [c["counter_valid_frames"] for c in calls(name)]

    def prompts(name):
        return [c["options"]["prompt"] for c in calls(name)]

    def spans(name):
        return [[s["start"], s["end"]] for s in out(name)["segments"]]

    def check(name, ok, observed):
        checks.append({"id": name, "passed": bool(ok), "observed": observed})

    options = [c["options"] for c in calls("L01")]
    check("L01", starts("L01") == [0, 0, 0] and out("L01")["text"] == "丙"
          and [x["temperature"] for x in options] == [0, .2, .4]
          and [(x["beam_size"], x["patience"], x["best_of"]) for x in options]
          == [(5, 1, None), (None, None, 3), (None, None, 3)], {"options": options})
    check("L02", len(calls("L02")) == 2 and out("L02")["text"] == "乙"
          and out("L02")["segments"][0]["compression_ratio"] == 3,
          {"last_failed_quality_result_still_returned": out("L02")})
    check("L03", len(calls("L03")) == 1 and out("L03")["text"] == ""
          and out("L03")["segments"] == [], out("L03"))
    boundary = [{"id": "L04" + x, "calls": len(calls("L04" + x)),
                 "text": out("L04" + x)["text"]} for x in "abcd"]
    check("L04", [x["calls"] for x in boundary] == [1, 1, 2, 1]
          and [x["text"] for x in boundary] == ["", "看", "看", "看"], boundary)
    none_cases = [{"id": "L05" + x, "calls": len(calls("L05" + x)),
                   "text": out("L05" + x)["text"]} for x in "abc"]
    check("L05", [x["calls"] for x in none_cases] == [2, 1, 2]
          and [x["text"] for x in none_cases] == ["", "看", "看"], none_cases)
    check("L06", starts("L06") == [0, 3000, 6000] and valid("L06") == [3000, 3000, 500]
          and all(c["padded_shape"] == [80, 3000] for c in calls("L06"))
          and spans("L06") == [[0, 30], [30, 60], [60, 65]]
          and prompts("L06") == [[], tk.encode("看"), tk.encode("看") + tk.encode("书")]
          and out("L06")["text"] == "看书页",
          {"starts": starts("L06"), "valid": valid("L06"), "spans": spans("L06"), "prompts": prompts("L06")})
    check("L07", starts("L07") == [0, 3000, 6000] and spans("L07") == [[0, 10], [30, 60], [60, 65]],
          {"starts": starts("L07"), "spans": spans("L07")})
    completed = [tk.timestamp_begin] + tk.encode("看") + [tk.timestamp_begin + 500]
    check("L08", starts("L08") == [0, 1000] and spans("L08") == [[0, 10], [10, 40]]
          and prompts("L08")[1] == completed and out("L08")["text"] == "看书",
          {"starts": starts("L08"), "spans": spans("L08"), "prompts": prompts("L08")})
    check("L09", starts("L09") == [0, 3000] and spans("L09") == [[0, 10], [10, 20], [30, 40]]
          and out("L09")["text"] == "看书页", {"starts": starts("L09"), "spans": spans("L09")})
    initial = tk.encode(" 上下文")
    reset = {x: prompts("L10" + x) for x in "abc"}
    check("L10", reset["a"] == [initial, initial + tk.encode("看")]
          and reset["b"] == reset["c"] == [initial, []]
          and all(out("L10" + x)["text"] == "看书" for x in "abc"), reset)
    unit = tk.encode(" a")
    carry = {x: prompts("L11" + x) for x in "ab"}
    check("L11", carry["a"] == [unit, unit * 9] and carry["b"] == [unit, unit]
          and all(out("L11" + x)["text"] == tk.decode(unit * 12 + tk.encode("书")) for x in "ab"), carry)
    clip = {x: {"starts": starts("L12" + x), "valid": valid("L12" + x),
                 "spans": spans("L12" + x), "prompts": prompts("L12" + x)} for x in "ab"}
    check("L12", clip["a"]["starts"] == clip["b"]["starts"] == [500, 4000]
          and clip["a"]["valid"] == [700, 500] and clip["b"]["valid"] == [700, 2500]
          and clip["a"]["spans"] == [[5, 12], [40, 45]] and clip["b"]["spans"] == [[5, 12], [40, 65]]
          and clip["a"]["prompts"] == clip["b"]["prompts"] == [[], tk.encode("看")], clip)
    empty = out("L13")
    check("L13", empty["text"] == "" and spans("L13") == [[0, 10]]
          and all(empty["segments"][0][key] == [] for key in ["tokens", "words"]), empty)
    instant = out("L14")
    check("L14", instant["text"] == "书" and spans("L14") == [[0, 0], [0, 10]]
          and instant["segments"][0]["text"] == "" and instant["segments"][0]["tokens"] == [],
          {"adversarial_token_order_not_normal_decoder_claim": True, "output": instant})
    check("L15", starts("L15") == [0, 3000, 3000, 6000]
          and [c["options"]["temperature"] for c in calls("L15")] == [0, 0, .6, 0]
          and prompts("L15") == [[], tk.encode("看"), tk.encode("看"), tk.encode("看")]
          and spans("L15") == [[0, 30], [60, 65]] and out("L15")["text"] == "看书",
          {"starts": starts("L15"), "prompts": prompts("L15"), "spans": spans("L15")})
    return checks


def run(output):
    if output.exists():
        raise FileExistsError("Preserve prior evidence; choose a new output directory")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for r in manifest["files"]:
        actual = identity(ROOT / r["local_path"])
        if actual["bytes"] != r["bytes"] or actual["sha256"] != r["sha256"]:
            raise ValueError("Fixed upstream identity changed: " + r["name"])
    versions = {n: importlib.metadata.version(n) for n in
                ["torch", "numpy", "tiktoken", "numba", "llvmlite", "regex", "more-itertools", "tqdm"]}
    expected = {"torch": "2.9.1+cpu", "numpy": "2.3.5", "tiktoken": "0.12.0", "numba": "0.62.1",
                "llvmlite": "0.45.1", "regex": "2026.9.29", "more-itertools": "10.8.0", "tqdm": "4.70.1"}
    if versions != expected:
        raise RuntimeError("Runtime differs from frozen B2 condition")
    torch.set_num_threads(1)
    sys.path.insert(0, str(SOURCE))
    import whisper
    transcribe_module = importlib.import_module("whisper.transcribe")
    if Path(transcribe_module.__file__).resolve() != (SOURCE / "whisper/transcribe.py").resolve():
        raise RuntimeError("Wrong original transcribe source imported")
    tk = whisper.tokenizer.get_tokenizer(True, num_languages=99, language="zh", task="transcribe")
    scenarios = make_scenarios(tk)
    output.mkdir(parents=True)
    write_json(output / "authored-scenarios.json", scenarios)
    results = []
    try:
        for scenario in scenarios:
            results.append(run_scenario(scenario, transcribe_module, whisper))
    except Exception as error:
        write_json(output / "interrupted.json", {"completed_scenarios": results,
                   "failed_scenario": scenario["id"], "error_type": type(error).__name__, "error": str(error)})
        raise
    write_json(output / "control-traces.json", results)
    checks = evaluate(results, tk)
    report = {"kind": "original_Whisper_transcribe_selected_control_flow_with_author_substitutes",
              "environment": {"python": platform.python_version(), "packages": versions,
                              "device": "cpu", "torch_threads": 1},
              "source_manifest": identity(MANIFEST),
              "implementation": [identity(HERE / n) for n in
                                 ["WHISPER_CONTROL_SPEC_V1.md", "whisper_control_probe.py"]],
              "imported_function_source": str(transcribe_module.__file__),
              "substitutions": ["counter matrix instead of waveform/log-Mel",
                                "bounded scripted decode callback instead of neural model"],
              "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
              "scenario_count": len(results), "decode_callback_count": sum(len(r["decode_calls"]) for r in results),
              "warnings": [w for r in results for w in r["warnings"]],
              "artifacts": [identity(p) for p in sorted(output.iterdir())],
              "not_run": ["real acoustic frontend", "neural encoder/decoder", "ASR", "training",
                          "model loading/weights", "language detection", "word timestamps/attention",
                          "hallucination_silence branches", "GPU", "listening", "performance benchmark"]}
    write_json(output / "report.json", report)
    print(json.dumps({k: report[k] for k in ["passed", "total", "scenario_count", "decode_callback_count", "warnings"]}))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/whisper-control-v1")
    run(parser.parse_args().output.resolve())
