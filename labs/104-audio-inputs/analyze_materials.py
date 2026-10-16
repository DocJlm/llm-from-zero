"""Measure the original signal fixtures against mathematical expectations on CPU."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import wave

import numpy as np


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_pcm(path: Path) -> tuple[np.ndarray, int, bytes]:
    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2 or audio.getcomptype() != "NONE":
            raise ValueError("This experiment accepts only uncompressed PCM16")
        rate, channels, frames = audio.getframerate(), audio.getnchannels(), audio.getnframes()
        payload = audio.readframes(frames)
    values = np.frombuffer(payload, dtype="<i2").reshape(-1, channels)
    if values.shape[0] != frames:
        raise ValueError("Incomplete WAV payload")
    return values.astype(np.float64) / 32768, rate, payload


def power_frames(x: np.ndarray, *, center: bool = True, drop_last: bool = False) -> np.ndarray:
    """Our explicit 400/160 NumPy recipe, not an execution of Whisper or torch.stft."""
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("Expected finite mono waveform")
    n_fft, hop = 400, 160
    if center:
        # Intentional interface contract: avoid silently inventing short-input padding.
        if len(x) <= n_fft // 2:
            raise ValueError("Centered reflection contract requires more than 200 samples")
        x = np.pad(x, (n_fft // 2, n_fft // 2), mode="reflect")
    elif len(x) < n_fft:
        raise ValueError("Uncentered recipe needs a full 400-sample window")
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n_fft) / n_fft)
    windows = np.stack([x[start:start + n_fft] for start in range(0, len(x) - n_fft + 1, hop)])
    spectrum = np.fft.rfft(windows * window, axis=-1)
    power = (np.abs(spectrum) ** 2).T
    return power[:, :-1] if drop_last else power


def normalized_log_power(power: np.ndarray) -> np.ndarray:
    """Algebra from the three final frontend operations, using authored power values."""
    values = np.log10(np.maximum(power, 1e-10))
    floor = float(np.max(values)) - 8
    return (np.maximum(values, floor) + 4) / 4


def peak_hz(x: np.ndarray, rate: int) -> float:
    return float(np.argmax(np.abs(np.fft.rfft(x))) * rate / len(x))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="A new result directory")
    args = parser.parse_args()
    manifest_path = args.materials / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    signals, metadata, failures = {}, {}, []
    for item in manifest["files"]:
        if Path(item["path"]).name != item["path"]:
            raise ValueError("Fixture paths must be plain filenames")
        path = args.materials / item["path"]
        x, rate, payload = read_pcm(path)
        checks = [sha256(path.read_bytes()) == item["sha256"],
                  sha256(payload) == item["payload_sha256"], len(payload) == item["payload_bytes"],
                  x.shape == (item["sample_frames"], item["channels"]), rate == item["sample_rate_hz"],
                  x.size == item["scalar_samples"], x.shape[0] / rate == item["duration_seconds"],
                  path.stat().st_size == item["bytes"]]
        if not all(checks):
            failures.append(item["id"])
        signals[item["id"]] = (x, rate, payload)
        metadata[item["id"]] = {"shape": list(x.shape), "rate_hz": rate,
                                "duration_seconds": len(x) / rate,
                                "rms_per_channel": np.sqrt(np.mean(x * x, axis=0)).tolist()}

    records = []

    def record(key, passed, expected, observed):
        records.append({"id": key, "passed": bool(passed), "expected": expected, "observed": observed})

    def mono(key):
        x = signals[key][0]
        if x.shape[1] != 1:
            raise ValueError("Explicit mono conversion required")
        return x[:, 0]

    record("B01_identity", not failures and len(signals) == 13, "13 exact WAV and payload identities", {"files": len(signals), "mismatches": failures})
    x, y = mono("tone_1k_16k"), mono("relabel_8k")
    pair = {"same_payload": signals["tone_1k_16k"][2] == signals["relabel_8k"][2],
            "duration_seconds": [len(x) / 16000, len(y) / 8000], "peak_hz": [peak_hz(x, 16000), peak_hz(y, 8000)]}
    record("B02_rate_label", pair == {"same_payload": True, "duration_seconds": [1.0, 2.0], "peak_hz": [1000.0, 500.0]}, "Same samples; half the rate doubles duration and halves the interpreted frequency", pair)

    alias_equal = signals["alias_3k_8k"][2] == signals["alias_5k_8k"][2]
    alias_peaks = [peak_hz(mono(k), 8000) for k in ["alias_3k_8k", "alias_5k_8k"]]
    record("B03_alias", alias_equal and alias_peaks == [3000.0, 3000.0], "Both authored sampled cosines produce the same PCM16 sequence and a 3000 Hz DFT peak", {"same_payload": alias_equal, "peak_hz": alias_peaks})

    stereo = signals["stereo_opposed"][0]
    mix = stereo.mean(axis=1)
    record("B04_downmix", np.array_equal(mix, mono("mono_mean")) and np.all(mix == 0), "Equal-weight mixing cancels this exact opposed stereo pair", {"max_absolute_mix": float(np.max(np.abs(mix))), "input_channel_rms": metadata["stereo_opposed"]["rms_per_channel"]})

    p = power_frames(x)
    phase_error = float(np.max(np.abs(p - power_frames(mono("phase_negative")))))
    record("B05_phase", phase_error < 1e-12 and not np.array_equal(x, mono("phase_negative")), "x and -x differ while their power spectrograms agree", {"max_absolute_power_difference": phase_error, "absolute_tolerance": 1e-12})

    a, b = mono("low_then_high"), mono("high_then_low")
    fa, fb = np.abs(np.fft.rfft(a)), np.abs(np.fft.rfft(b))
    relative = float(np.max(np.abs(fa - fb)) / max(float(fa.max()), 1.0))
    pa, pb = power_frames(a), power_frames(b)
    peaks = [[float(np.argmax(z[:, t]) * 16000 / 400) for t in [20, 120]] for z in [pa, pb]]
    record("B06_order", relative < 1e-12 and peaks == [[400.0, 2000.0], [2000.0, 400.0]], "A half-file circular shift preserves whole-file magnitude but changes local tone order", {"relative_magnitude_difference": relative, "relative_tolerance": 1e-12, "frame_centers_seconds": [0.2, 1.2], "local_peak_hz": peaks})

    padded = np.pad(x, (0, 29 * 16000))
    counts = {"one_second_centered": p.shape[1], "one_second_drop_last": power_frames(x, drop_last=True).shape[1],
              "one_second_uncentered": power_frames(x, center=False).shape[1],
              "thirty_second_drop_last": power_frames(padded, drop_last=True).shape[1]}
    try:
        power_frames(mono("short_200"))
    except ValueError:
        short_rejected = True
    else:
        short_rejected = False
    record("B07_windows", counts == {"one_second_centered": 101, "one_second_drop_last": 100, "one_second_uncentered": 98, "thirty_second_drop_last": 3000} and short_rejected, "Explicit window recipe gives 101/100/98/3000 frames; its 200-sample input contract rejects", {"counts": counts, "short_rejected_by_our_contract": short_rejected})

    endpoints = mono("pcm_extremes").tolist()
    clipped = mono("clipped_1k")
    rails = int(np.count_nonzero((clipped == -1) | (clipped == 32767 / 32768)))
    record("B08_pcm", endpoints == [-1.0, -1 / 32768, 0.0, 1 / 32768, 32767 / 32768] and rails > 0, "PCM16 endpoints are asymmetric; over-range authored cosine is saturated", {"normalized_endpoints": endpoints, "clipped_samples_at_rails": rails, "clipped_peak": float(clipped.max()), "clipped_min": float(clipped.min())})

    silent = normalized_log_power(np.zeros((2, 3)))
    quiet = np.full((2, 3), 1e-10)
    alone = normalized_log_power(quiet)
    together = normalized_log_power(np.stack([quiet, np.ones_like(quiet)]))[0]
    loud = normalized_log_power(np.array([1e4]))
    record("B09_log_algebra", np.all(silent == -1.5) and np.all(alone == -1.5) and np.all(together == -1.0) and loud[0] == 2.0, "These operations are not a hard [-1,1] clamp; a global maximum can couple authored batch items", {"silence": float(silent[0, 0]), "quiet_alone": float(alone[0, 0]), "quiet_with_loud": float(together[0, 0]), "large_authored_power": float(loud[0]), "scope": "NumPy algebra on authored powers; no mel filters or Whisper execution"})

    valid = np.array([2.0, 4.0])
    zero_pad = np.concatenate([valid, [0.0, 0.0]])
    negative_pad = np.concatenate([valid, [-20.0, -20.0]])
    means = [float(valid.mean()), float(zero_pad.mean()), float(negative_pad.mean())]
    record("B10_pooling", means == [3.0, 1.5, -8.5], "Padding values change unmasked means; length-aware pooling must exclude padding", {"valid_zero_pad_negative_pad_means": means, "scope": "Pooling arithmetic only, not an attention-model experiment"})

    report = {
        "schema_version": 1, "kind": "measured_original_signal_and_algebra_checks",
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "device": "cpu"},
        "inputs": {"manifest_sha256": sha256(manifest_path.read_bytes()), "analyzer_sha256": sha256(Path(__file__).read_bytes())},
        "metadata": metadata, "checks": records, "passed": all(r["passed"] for r in records),
        "limits": ["No pretrained model or upstream frontend executed", "No speech-recognition, semantic or perceptual quality measured",
                   "No auditory review", "No genuine resampling implemented in this first material batch"],
    }
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(records), "passed": report["passed"], "output": str(args.out)}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
