"""Create original PCM16 teaching signals. No voices, models, downloads or APIs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import wave

import numpy as np


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tone(hz: int, rate: int, frames: int, amplitude: float = 0.5) -> np.ndarray:
    # Endpoint excluded: frames / rate is the file duration.
    return amplitude * np.cos(2 * np.pi * hz * np.arange(frames, dtype=np.float64) / rate)


def pcm16(signal: np.ndarray) -> np.ndarray:
    # Explicit round-to-nearest-even and saturation, not integer wraparound.
    return np.clip(np.rint(signal * 32768), -32768, 32767).astype("<i2")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new output directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)

    q = pcm16(tone(1000, 16000, 16000))
    lo = pcm16(tone(400, 16000, 16000))
    hi = pcm16(tone(2000, 16000, 16000))
    cases = [
        ("tone_1k_16k", q, 16000, "0.5*cos(2*pi*1000*n/16000), n=0..15999"),
        ("relabel_8k", q, 8000, "Same PCM payload as tone_1k_16k; only the WAV rate changes"),
        ("alias_3k_8k", pcm16(tone(3000, 8000, 8000)), 8000, "Sample a 3000 Hz cosine at 8000 Hz"),
        ("alias_5k_8k", pcm16(tone(5000, 8000, 8000)), 8000, "Sample a 5000 Hz cosine at 8000 Hz"),
        ("phase_negative", -q, 16000, "Negate tone_1k_16k PCM values; no -32768 in this source"),
        ("stereo_opposed", np.column_stack((q, -q)), 16000, "Left=q, right=-q; interleaved two-channel PCM"),
        ("mono_mean", np.zeros(16000, dtype="<i2"), 16000, "Exact equal-weight mean of opposed channels"),
        ("low_then_high", np.concatenate((lo, hi)), 16000, "1 s at 400 Hz followed by 1 s at 2000 Hz"),
        ("high_then_low", np.concatenate((hi, lo)), 16000, "Circular shift low_then_high by 16000 sample frames"),
        ("short_200", q[:200], 16000, "First 200 sample frames of tone_1k_16k"),
        ("silence", np.zeros(16000, dtype="<i2"), 16000, "16000 exactly zero PCM values"),
        ("clipped_1k", pcm16(tone(1000, 16000, 16000, 1.25)), 16000, "1.25*cos(2*pi*1000*n/16000), rounded then saturated"),
        ("pcm_extremes", np.array([-32768, -1, 0, 1, 32767], dtype="<i2"), 16000, "Five authored integer values; not meaningful listening material"),
    ]
    files = []
    for name, data, rate, origin in cases:
        data = np.asarray(data, dtype="<i2")
        channels = 1 if data.ndim == 1 else data.shape[1]
        frames = data.shape[0]
        payload = data.tobytes(order="C")
        path = args.out / (name + ".wav")
        with wave.open(str(path), "wb") as audio:
            audio.setnchannels(channels)
            audio.setsampwidth(2)
            audio.setframerate(rate)
            audio.writeframes(payload)
        encoded = path.read_bytes()
        files.append({
            "id": name, "path": path.name, "origin": origin,
            "encoding": "little-endian signed PCM16", "sample_rate_hz": rate,
            "channels": channels, "sample_frames": frames, "scalar_samples": frames * channels,
            "duration_seconds": frames / rate, "payload_bytes": len(payload),
            "payload_sha256": sha256(payload), "bytes": len(encoded), "sha256": sha256(encoded),
        })
    manifest = {
        "schema_version": 1, "kind": "original_authored_signals",
        "generator": {"path": "make_materials.py", "sha256": sha256(Path(__file__).read_bytes())},
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "platform": sys.platform},
        "quantization": "rint(x*32768), clip [-32768,32767], little-endian int16",
        "auditory_review": False, "models_run": [], "files": files,
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.out), "wav_files": len(files), "payload_bytes": sum(x["payload_bytes"] for x in files)}))


if __name__ == "__main__":
    main()
