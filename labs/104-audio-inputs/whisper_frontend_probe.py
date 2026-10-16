"""Execute only the fixed upstream Whisper audio frontend, on CPU, without weights."""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import types

import numpy as np
import torch

from analyze_materials import read_pcm


SOURCE_HASHES = {
    "whisper/audio.py": "36ed287b2de3eaf40207cd2a44a8d45d57ea5c212a39df07401d4fcb4d5a5a1a",
    "whisper/utils.py": "c25990446ab7dd5ba30bd52bd4f0e6537f11b5e361a015f02c21355d41027b05",
    "whisper/assets/mel_filters.npz": "7450ae70723a5ef9d341e3cee628c7cb0177f36ce42c44b7ed2bf3325f0f6d4c",
    "LICENSE": "b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_fixed_audio(root: Path):
    for relative, expected in SOURCE_HASHES.items():
        if digest((root / relative).read_bytes()) != expected:
            raise ValueError("Upstream identity mismatch: " + relative)
    # The real package __init__ is never imported. Only the original audio module
    # and original three-line exact_div function are executed under a private name.
    prefix = "llm_zero_whisper_frontend_v1"
    package = types.ModuleType(prefix)
    package.__path__ = [str(root / "whisper")]
    helper = types.ModuleType(prefix + ".utils")
    path = root / "whisper/utils.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "exact_div")
    if (node.lineno, node.end_lineno) != (24, 26):
        raise ValueError("Unexpected helper source range")
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), helper.__dict__)
    sys.modules[prefix], sys.modules[prefix + ".utils"] = package, helper
    module_spec = importlib.util.spec_from_file_location(prefix + ".audio", root / "whisper/audio.py")
    module = importlib.util.module_from_spec(module_spec)
    sys.modules[module_spec.name] = module
    module_spec.loader.exec_module(module)
    return module


def validate_waveform(x: np.ndarray, sample_rate: int):
    if sample_rate != 16000:
        raise ValueError("Explicit sample rate must be16000; no implicit resampling")
    if not isinstance(x, np.ndarray) or x.ndim != 1:
        raise ValueError("Expected explicit mono layout [time]")
    if x.dtype != np.float32:
        raise ValueError("Expected normalized float32 waveform; no implicit dtype/scaling conversion")
    if not np.isfinite(x).all():
        raise ValueError("Waveform contains non-finite values")
    if len(x) <= 200:
        raise ValueError("Current centered-reflection contract requires more than200 samples")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Fixed upstream tree, including whisper/assets and LICENSE")
    parser.add_argument("--materials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    torch.set_num_threads(1)
    torch.set_default_dtype(torch.float32)
    audio = load_fixed_audio(args.source_root.resolve())
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("The file-path cases require an installed ffmpeg")
    manifest_path = args.materials / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {r["id"]: r for r in manifest["files"]}
    for row in entries.values():
        if digest((args.materials / row["path"]).read_bytes()) != row["sha256"]:
            raise ValueError("Changed frozen material: " + row["id"])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "arrays").mkdir()
    checks, files, raw_cases = [], [], []

    def save(name, values, role):
        if isinstance(values, torch.Tensor):
            values = values.detach().cpu().numpy()
        values = np.ascontiguousarray(values)
        path = args.out / "arrays" / (name + ".npz")
        np.savez_compressed(path, values=values)
        finite = np.isfinite(values)
        record = {"path": path.relative_to(args.out).as_posix(), "role": role, "shape": list(values.shape),
                  "dtype": values.dtype.str, "bytes": path.stat().st_size, "sha256": digest(path.read_bytes()),
                  "array_sha256": digest(values.tobytes()), "nonfinite_count": int((~finite).sum()),
                  "finite_min": float(values[finite].min()) if finite.any() else None,
                  "finite_max": float(values[finite].max()) if finite.any() else None}
        files.append(record)
        return record

    def check(key, passed, expected, observed):
        checks.append({"id": key, "passed": bool(passed), "expected": expected, "observed": observed})

    def waveform(name):
        return read_pcm(args.materials / entries[name]["path"])[0][:, 0].astype(np.float32)

    def mel(x, n_mels=80):
        return audio.log_mel_spectrogram(x, n_mels=n_mels, device="cpu")

    def difference(a, b):
        return float(torch.max(torch.abs(a - b)).item())

    bank_stats = []
    for bands in [80, 128]:
        bank = audio.mel_filters("cpu", bands)
        bank_stats.append({"n_mels": bands, "shape": list(bank.shape), "dtype": str(bank.dtype),
                           "finite": bool(torch.isfinite(bank).all()), "minimum": float(bank.min()),
                           "maximum": float(bank.max()), "positive_entries": int((bank > 0).sum()),
                           "empty_rows": int((bank.sum(dim=1) == 0).sum())})
    check("F01", all(r["shape"] == [r["n_mels"], 201] and r["dtype"] == "torch.float32" and r["finite"] and r["minimum"] >= 0 and r["empty_rows"] == 0 for r in bank_stats),
          "Fixed source identities; actual80/128 by201 float32 finite nonnegative filterbanks with no empty rows", bank_stats)

    x = waveform("tone_1k_16k")
    validate_waveform(x, 16000)
    decoded = audio.load_audio(str(args.materials / entries["tone_1k_16k"]["path"]))
    mx, mfile = mel(x), mel(str(args.materials / entries["tone_1k_16k"]["path"]))
    save("F02_explicit_waveform", x, "explicit PCM16 decode divided by32768")
    save("F02_ffmpeg_waveform", decoded, "original load_audio output")
    save("F02_array_mel", mx, "original log_mel_spectrogram on explicit array")
    save("F02_file_mel", mfile, "original log_mel_spectrogram on file string")
    check("F02", np.array_equal(x, decoded) and difference(mx, mfile) < 1e-6,
          "Same-rate mono PCM16 file decode equals explicit float32 conversion; mel difference<1e-6",
          {"waveform_equal": bool(np.array_equal(x, decoded)), "mel_max_difference": difference(mx, mfile)})

    raw_8k = waveform("alias_3k_8k")
    from_file = audio.load_audio(str(args.materials / entries["alias_3k_8k"]["path"]))
    raw_mel, converted_mel = mel(raw_8k), mel(from_file)
    try:
        validate_waveform(raw_8k, 8000)
    except ValueError as e:
        rate_error = str(e)
    else:
        rate_error = None
    save("F03_raw8k_interpreted16k_mel", raw_mel, "array branch cannot infer actual sample rate")
    save("F03_ffmpeg16k_waveform", from_file, "actual FFmpeg resample8k to16k")
    save("F03_file_mel", converted_mel, "resampled waveform frontend")
    check("F03", len(from_file) == 16000 and raw_mel.shape[-1] == 50 and converted_mel.shape[-1] == 100 and rate_error is not None,
          "File branch resamples to16000 points/100 frames; direct8000-point array gives50 frames; wrapper rejects8k metadata",
          {"decoded_samples": len(from_file), "raw_array_frames": raw_mel.shape[-1], "file_frames": converted_mel.shape[-1], "wrapper_error": rate_error})

    stereo = read_pcm(args.materials / entries["stereo_opposed"]["path"])[0].astype(np.float32)
    ff_mono = audio.load_audio(str(args.materials / entries["stereo_opposed"]["path"]))
    mean_mono = stereo.mean(axis=1)
    save("F04_ffmpeg_downmix", ff_mono, "actual file branch default downmix")
    save("F04_authored_mean", mean_mono, "explicit equal-weight authored policy")
    check("F04", ff_mono.ndim == 1 and len(ff_mono) == 16000,
          "Actual default file output is mono16000; compare values without assuming universal downmix coefficients",
          {"ffmpeg_max_abs": float(np.max(np.abs(ff_mono))), "mean_max_abs": float(np.max(np.abs(mean_mono))),
           "left_rms": float(np.sqrt(np.mean(stereo[:, 0] ** 2))), "ffmpeg_vs_mean_max_error": float(np.max(np.abs(ff_mono - mean_mono)))})

    padded = audio.pad_or_trim(x)
    full80, full128 = mel(padded, 80), mel(padded, 128)
    save("F05_waveform_padded_mel80", full80, "pad waveform to30s then frontend")
    save("F05_waveform_padded_mel128", full128, "same waveform with128 actual bank")
    check("F05", tuple(full80.shape) == (80, 3000) and tuple(full128.shape) == (128, 3000) and torch.isfinite(full80).all() and torch.isfinite(full128).all(),
          "Actual30s frontend produces80/128 by3000, finite", {"mel80_shape": list(full80.shape), "mel128_shape": list(full128.shape)})

    short_cases = []
    for n in [0, 200, 201]:
        values = np.zeros(n, dtype=np.float32)
        try:
            result = mel(values)
            row = {"input_samples": n, "status": "returned", "shape": list(result.shape)}
            save("F06_short_" + str(n), result, "unmodified frontend short-input return")
        except Exception as e:
            row = {"input_samples": n, "status": "error", "error_type": type(e).__name__, "message": str(e)}
        short_cases.append(row)
    check("F06", [r["status"] for r in short_cases] == ["error", "error", "returned"] and short_cases[-1].get("shape") == [80, 1],
          "Actual0/200-point reflect cases error;201-point input returns80 by1 after dropping final frame", short_cases)

    quiet_zero, full_zero = mel(np.zeros(16000, dtype=np.float32)), mel(np.zeros(480000, dtype=np.float32))
    save("F07_silence_1s", quiet_zero, "actual zero-waveform frontend")
    save("F07_silence_30s", full_zero, "actual padded zero-waveform frontend")
    zerr = max(float((quiet_zero + 1.5).abs().max()), float((full_zero + 1.5).abs().max()))
    check("F07", zerr < 1e-6, "Both actual silent inputs yield-1.5 within1e-6", {"maximum_error_from_minus1_5": zerr})

    minus = mel(-x)
    save("F08_negative_waveform_mel", minus, "same frontend on-x")
    check("F08", difference(mx, minus) < 1e-6, "x and-x mel agree within1e-6", {"maximum_difference": difference(mx, minus)})

    quiet = x * np.float32(1e-3)
    alone, batch = mel(quiet), mel(np.stack([quiet, x]))
    long_input = np.concatenate([quiet, x])
    long_mel = mel(long_input)
    batch_difference = difference(alone, batch[0])
    interior_difference = difference(alone[:, 20:80], long_mel[:, 20:80])
    save("F09_quiet_alone", alone, "actual single-sequence frontend")
    save("F09_quiet_loud_batch", batch, "raw two-sequence frontend sharing global maximum")
    save("F09_quiet_then_loud_long", long_mel, "whole2s waveform frontend")
    check("F09", batch_difference > 1e-4 and interior_difference > 1e-4,
          "At least one value changes with louder batch companion and louder later segment; compare interior frames20:80",
          {"batch_max_difference": batch_difference, "later_segment_interior_max_difference": interior_difference,
           "note": "Raw batch normalization scope; not a test of a pretrained transcription batching implementation"})

    cases = {"int16": (x * 32768).astype(np.int16), "float64": x.astype(np.float64),
             "nan": x.copy(), "inf": x.copy(), "channels_first": stereo.T.copy(), "time_channels": stereo.copy()}
    cases["nan"][0] = np.nan
    cases["inf"][0] = np.inf
    for name, values in cases.items():
        row = {"case": name, "input_shape": list(values.shape), "input_dtype": str(values.dtype)}
        try:
            raw = mel(values)
            row["raw_status"] = "returned"
            row["raw_output"] = save("F10_" + name, raw, "raw upstream boundary return, not validated input")
        except Exception as e:
            row.update(raw_status="error", raw_error_type=type(e).__name__, raw_message=str(e))
        try:
            validate_waveform(values, 16000)
            row["wrapper_status"] = "accepted"
        except ValueError as e:
            row.update(wrapper_status="rejected", wrapper_message=str(e))
        raw_cases.append(row)
    channels_row = next(r for r in raw_cases if r["case"] == "channels_first")
    check("F10", all(r["wrapper_status"] == "rejected" for r in raw_cases) and channels_row.get("raw_output", {}).get("shape") == [2, 80, 100],
          "Wrapper rejects all six contract violations; raw[2,time] is processed as batch, not downmixed", raw_cases)

    feature_padded = audio.pad_or_trim(mx, audio.N_FRAMES)
    save("F11_feature_zero_padded", feature_padded, "frontend1s first, then zero-pad feature values")
    pad_difference = difference(full80, feature_padded)
    check("F11", tuple(feature_padded.shape) == tuple(full80.shape) and pad_difference > 1e-4,
          "Equal shapes do not equate waveform-padding and feature-zero-padding",
          {"max_difference": pad_difference, "early_frames0_90_difference": difference(full80[:, :90], feature_padded[:, :90]),
           "boundary_frames90_110_difference": difference(full80[:, 90:110], feature_padded[:, 90:110]),
           "tail_frames2000_on_difference": difference(full80[:, 2000:], feature_padded[:, 2000:])})

    longer = mel(np.pad(x, (0, 480160 - len(x))))
    save("F12_480160_samples_mel", longer, "actual30.01s input, no encoder")
    check("F12", full80.shape[-1] == 3000 and longer.shape[-1] == 3001,
          "480000/480160 samples produce3000/3001 mel time frames",
          {"actual_mel_frames": [full80.shape[-1], longer.shape[-1]], "derived_stride2_positions": [1500, 1501], "encoder_executed": False})

    centers = np.arange(3000, dtype=np.int64) * 160
    begin, end = centers - 200, centers + 200
    center_valid = (centers >= 0) & (centers < 16000)
    all_valid = (begin >= 0) & (end <= 16000)
    any_valid = (begin < 16000) & (end > 0)
    for name, values in [("center", center_valid), ("whole_window", all_valid), ("overlap", any_valid)]:
        save("F13_" + name + "_mask", values, "authored sample-support mask, not passed to an encoder")
    counts = [int(v.sum()) for v in [center_valid, all_valid, any_valid]]
    boundary_rows = [{"frame": int(i), "start_sample": int(begin[i]), "stop_sample_exclusive": int(end[i]),
                      "center_valid": bool(center_valid[i]), "whole_window_valid": bool(all_valid[i]), "any_overlap": bool(any_valid[i])}
                     for i in [0, 1, 2, 98, 99, 100, 101, 102]]
    check("F13", counts == [100, 97, 102], "Three explicit sample-support policies count100/97/102 windows", {"counts_center_whole_overlap": counts, "boundary_rows": boundary_rows})

    version = subprocess.check_output([ffmpeg, "-version"], text=True, encoding="utf-8")
    (args.out / "ffmpeg-version.txt").write_text(version, encoding="utf-8")
    report = {"schema_version": 1, "kind": "actual_fixed_whisper_audio_frontend_no_weights",
              "environment": {"python": platform.python_version(), "numpy": np.__version__, "torch": torch.__version__, "device": "cpu", "torch_threads": torch.get_num_threads()},
              "identity": {"script_sha256": digest(Path(__file__).read_bytes()),
                           "spec_sha256": digest(Path(__file__).with_name("FRONTEND_SPEC_V1.md").read_bytes()),
                           "source_manifest_sha256": digest(manifest_path.read_bytes()), "upstream": SOURCE_HASHES,
                           "ffmpeg_binary_sha256": digest(Path(ffmpeg).read_bytes()), "ffmpeg_version": version.splitlines()[0]},
              "loader_scope": "Original audio.py under private namespace; original utils.exact_div AST24-26 only; no original package __init__",
              "files": files, "checks": checks, "passed": all(c["passed"] for c in checks),
              "model_loaded": False, "weights_downloaded": False, "auditory_review": False,
              "limits": ["No ASR, learned encoder, tokenizer, or codec executed", "FFmpeg defaults are observed for this build and these files",
                         "Raw invalid-input returns and exceptions are diagnostic, not accepted input", "Support masks describe windows before learned context mixing"]}
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(checks), "passed": report["passed"], "arrays": len(files), "output": str(args.out)}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
