"""Consume saved real resampling outputs through the fixed CPU Whisper frontend."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform

import numpy as np
import torch

from whisper_frontend_probe import digest, load_fixed_audio, validate_waveform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--resample-results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    audio = load_fixed_audio(args.source_root.resolve())
    source_path = args.resample_results / "report.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if not source["passed"]:
        raise ValueError("Source resampling run is not accepted")
    identities = {r["path"]: r for r in source["files"]}
    names = ["R01_resampled_16k", "R03_naive_16k", "R03_filtered_16k", "R04_output_16001"]
    expected_samples = [16000, 16000, 16000, 16001]
    # Before running: all four have16000Hz, floor(N/160)=100 raw frames and
    # 3000 frames after explicit waveform padding; cast error must be <1e-6.
    args.out.mkdir(parents=True, exist_ok=False)
    records, features = [], []
    for name, count in zip(names, expected_samples):
        relative = "arrays/" + name + ".npy"
        identity = identities[relative]
        path = args.resample_results / relative
        if digest(path.read_bytes()) != identity["sha256"]:
            raise ValueError("Resampling file identity changed: " + relative)
        original = np.load(path, allow_pickle=False)
        if list(original.shape) != identity["shape"] or original.dtype.str != identity["dtype"] or digest(original.tobytes()) != identity["array_sha256"]:
            raise ValueError("Resampling array identity changed")
        converted = original.astype(np.float32)
        rate = identity["sample_rate_hz"]
        validate_waveform(converted, rate)
        raw = audio.log_mel_spectrogram(converted, n_mels=80, device="cpu")
        padded = audio.log_mel_spectrogram(audio.pad_or_trim(converted), n_mels=80, device="cpu")
        cast_error = float(np.max(np.abs(original - converted.astype(np.float64))))
        output = args.out / (name + ".npz")
        np.savez_compressed(output, waveform=converted, raw_mel=raw.numpy(), padded_mel=padded.numpy())
        features.append(raw)
        records.append({"id": name, "passed": bool(len(converted) == count and tuple(raw.shape) == (80, 100)
                                                   and tuple(padded.shape) == (80, 3000) and cast_error < 1e-6
                                                   and torch.isfinite(raw).all() and torch.isfinite(padded).all()),
                        "source_file_sha256": identity["sha256"], "source_array_sha256": identity["array_sha256"],
                        "source_dtype": identity["dtype"], "converted_dtype": converted.dtype.str,
                        "converted_waveform_sha256": digest(converted.tobytes()), "sample_rate_hz": rate,
                        "valid_sample_frames": len(converted), "effective_duration_seconds": len(converted) / rate,
                        "float_cast_max_error": cast_error, "raw_shape": list(raw.shape), "padded_shape": list(padded.shape),
                        "path": output.name, "bytes": output.stat().st_size, "sha256": digest(output.read_bytes()),
                        "raw_mel_sha256": digest(raw.numpy().tobytes()), "padded_mel_sha256": digest(padded.numpy().tobytes())})
    difference = float((features[1] - features[2]).abs().max())
    report = {"kind": "saved_resampler_to_actual_frontend_bridge", "environment": {"python": platform.python_version(), "numpy": np.__version__, "torch": torch.__version__, "device": "cpu"},
              "source_report_sha256": digest(source_path.read_bytes()), "script_sha256": digest(Path(__file__).read_bytes()),
              "frontend_loader_sha256": digest(Path(__file__).with_name("whisper_frontend_probe.py").read_bytes()),
              "records": records, "passed": all(r["passed"] for r in records),
              "naive_vs_filtered_mel_max_difference": difference,
              "limits": ["Resampler was not rerun; saved float64 outputs were consumed", "The4th case has16001 valid samples but100 raw mel frames; padding policy remains explicit",
                         "Mel difference is not an ASR score", "No learned encoder, weights, GPU or listening evaluation"]}
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "passed": report["passed"], "mel_difference": difference}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
