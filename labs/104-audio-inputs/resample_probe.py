"""Run the fixed SciPy resampling cases without models or network access."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
from pathlib import Path
import platform
import wave

import numpy as np
import scipy
from scipy.signal import firwin, resample_poly

from analyze_materials import read_pcm
from make_materials import pcm16, tone


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def amplitude(x: np.ndarray, rate: int, hz: int, start: int, stop: int) -> float:
    times = np.arange(start, stop, dtype=np.float64) / rate
    return float(2 * abs(np.sum(x[start:stop] * np.exp(-2j * np.pi * hz * times))) / (stop - start))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if scipy.__version__ != "1.16.3":
        raise ValueError("This reference probe fixes SciPy 1.16.3; use a separate versioned run for another release")
    spec = Path(__file__).with_name("FRONTEND_SPEC_V1.md")
    source_manifest = args.materials / "manifest.json"
    source = json.loads(source_manifest.read_text(encoding="utf-8"))
    entry = next(x for x in source["files"] if x["id"] == "alias_3k_8k")
    source_path = args.materials / entry["path"]
    if digest(source_path.read_bytes()) != entry["sha256"]:
        raise ValueError("Source WAV identity changed")
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "arrays").mkdir()
    (args.out / "wav").mkdir()
    files, checks = [], []

    def array(name, values, rate=None, role="measurement"):
        values = np.ascontiguousarray(values, dtype=np.float64)
        path = args.out / "arrays" / (name + ".npy")
        np.save(path, values, allow_pickle=False)
        item = {"path": path.relative_to(args.out).as_posix(), "role": role,
                "bytes": path.stat().st_size, "sha256": digest(path.read_bytes()),
                "array_sha256": digest(values.tobytes()), "shape": list(values.shape), "dtype": values.dtype.str,
                "minimum": float(values.min()), "maximum": float(values.max())}
        if rate is not None:
            item.update(sample_rate_hz=rate, sample_frames=values.shape[0], duration_seconds=values.shape[0] / rate)
        files.append(item)

    def wav(name, values, rate, role):
        q = pcm16(values)
        path = args.out / "wav" / (name + ".wav")
        with wave.open(str(path), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            stream.writeframes(q.tobytes())
        quantized = q.astype(np.float64) / 32768
        files.append({"path": path.relative_to(args.out).as_posix(), "role": role, "bytes": path.stat().st_size,
                      "sha256": digest(path.read_bytes()), "sample_rate_hz": rate, "sample_frames": len(q),
                      "duration_seconds": len(q) / rate,
                      "maximum_quantization_error": float(np.max(np.abs(values - quantized))),
                      "auditory_review": False})

    def check(key, passed, expected, observed):
        checks.append({"id": key, "passed": bool(passed), "expected": expected, "observed": observed})

    def resample(x, up, down, **kwargs):
        return resample_poly(x, up, down, axis=0, window=kwargs.pop("window", ("kaiser", 5.0)),
                             padtype=kwargs.pop("padtype", "constant"), **kwargs)

    x = read_pcm(source_path)[0][:, 0]
    y = resample(x, 2, 1, cval=0)
    ideal = tone(3000, 16000, 16000)
    error = np.abs(y - ideal)
    peak = float(np.argmax(np.abs(np.fft.rfft(y[320:-320]))) * 16000 / len(y[320:-320]))
    array("R01_input_8k", x, 8000, "frozen PCM16 decoded to float64")
    array("R01_resampled_16k", y, 16000)
    array("R01_analytic_reference", ideal, 16000, "authored continuous-cosine reference, not a resampler")
    wav("R01_resampled_16k", y, 16000, "quantized listening copy; measurements use float64 array")
    check("R01", len(y) == 16000 and peak == 3000 and error[320:-320].max() < 0.01,
          "16000 points/1 second; interior peak3000Hz; interior absolute error<0.01",
          {"shape": list(y.shape), "duration_seconds": len(y) / 16000, "interior_peak_hz": peak,
           "interior_max_absolute_error": float(error[320:-320].max()),
           "boundary_max_absolute_error": float(max(error[:320].max(), error[-320:].max()))})

    label_peak = float(np.argmax(np.abs(np.fft.rfft(x))) * 16000 / len(x))
    check("R02", len(x) == 8000 and label_peak == 6000,
          "A label-only16k interpretation is8000 points/0.5 second/6000Hz, not R01",
          {"sample_frames": len(x), "interpreted_rate_hz": 16000, "duration_seconds": len(x) / 16000, "peak_hz": label_peak})

    mix = tone(1000, 48000, 48000, 0.25) + tone(12000, 48000, 48000, 0.25)
    # The actual source for both paths is the same quantized original WAV, not the ideal formula.
    wav("R03_source_48k", mix, 48000, "original authored two-tone source")
    mix = read_pcm(args.out / "wav" / "R03_source_48k.wav")[0][:, 0]
    naive, filtered = mix[::3], resample(mix, 1, 3, cval=0)
    a_naive = amplitude(naive, 16000, 4000, 320, 15680)
    a_filtered = amplitude(filtered, 16000, 4000, 320, 15680)
    a_low = amplitude(filtered, 16000, 1000, 320, 15680)
    attenuation = float(20 * np.log10(max(a_filtered, 1e-16) / a_naive))
    for name, values, rate in [("R03_input_48k", mix, 48000), ("R03_naive_16k", naive, 16000), ("R03_filtered_16k", filtered, 16000)]:
        array(name, values, rate)
    wav("R03_naive_16k", naive, 16000, "quantized diagnostic copy")
    wav("R03_filtered_16k", filtered, 16000, "quantized diagnostic copy")
    check("R03", a_naive > 0.24 and attenuation < -30 and abs(a_low - 0.25) / 0.25 < 0.01,
          "Naive4k amplitude>0.24; filtered alias reduced by30dB or more; low-tone relative error<1%",
          {"naive_4k_amplitude": a_naive, "filtered_4k_amplitude": a_filtered, "alias_change_db": attenuation,
           "filtered_1k_amplitude": a_low, "low_tone_relative_error": abs(a_low - 0.25) / 0.25,
           "measurement_sample_range_half_open": [320, 15680]})

    odd = pcm16(tone(1000, 48000, 48001)).astype(np.float64) / 32768
    odd_out = resample(odd, 1, 3, cval=0)
    array("R04_input_48001", odd, 48000)
    array("R04_output_16001", odd_out, 16000)
    duration_delta = len(odd_out) / 16000 - len(odd) / 48000
    check("R04", len(odd_out) == 16001 and 0 <= duration_delta < 1 / 16000,
          "ceil(48001/3)=16001; duration excess is less than one output sample interval",
          {"input_samples": len(odd), "output_samples": len(odd_out), "input_duration": len(odd) / 48000,
           "output_duration": len(odd_out) / 16000, "duration_delta_seconds": duration_delta})

    ones = np.ones(33, dtype=np.float64)
    zero_edge = resample(ones, 1, 3, cval=0)
    line_edge = resample(ones, 1, 3, padtype="line")
    array("R06_constant_input", ones, 48000)
    array("R06_zero_extension", zero_edge, 16000)
    array("R06_line_extension", line_edge, 16000)
    check("R06", np.max(np.abs(line_edge - 1)) < 1e-12,
          "Line-extended constant input stays1 within1e-12; zero-extension boundary values are reported rather than assumed",
          {"input_first": 1.0, "zero_extension_first": float(zero_edge[0]), "line_extension_first": float(line_edge[0]),
           "zero_extension_max_error": float(np.max(np.abs(zero_edge - 1))), "line_extension_max_error": float(np.max(np.abs(line_edge - 1))),
           "alignment_note": "Time-zero alignment does not assert equality of numerical endpoint amplitudes"})

    taps2 = firwin(41, 1 / 2, window=("kaiser", 5.0))
    taps3 = firwin(61, 1 / 3, window=("kaiser", 5.0))
    array("FIR_up2_base", taps2, role="41 coefficients before up gain and filter padding")
    array("FIR_down3_base", taps3, role="61 coefficients before filter padding")
    short = 0.2 * np.cos(np.arange(37) * 0.17) + 0.1 * np.sin(np.arange(37) * 0.41)
    # Independent explicit insert-zero/convolve/decimate construction for ratio2/3.
    expanded = np.zeros((len(short) - 1) * 2 + 1)
    expanded[::2] = short
    padded_filter = np.pad(taps3 * 2, (3, 0))
    dense = np.convolve(expanded, padded_filter)[::3][11:11 + 25]
    poly = resample(short, 2, 3, cval=0)
    dense_error = float(np.max(np.abs(dense - poly)))
    for name, values in [("R07_input", short), ("R07_padded_filter", padded_filter), ("R07_dense", dense), ("R07_polyphase", poly)]:
        array(name, values)
    check("R07", len(poly) == 25 and dense_error < 1e-12,
          "37 samples at ratio2/3 ->25 outputs; dense convolution and library polyphase agree within1e-12",
          {"output_samples": len(poly), "max_absolute_difference": dense_error, "pre_remove_output_samples": 11})

    unreduced = resample(x, 6, 3, cval=0)
    explicit = resample(x, 2, 1, window=taps2, cval=0)
    gcd_error, filter_error = float(np.max(np.abs(unreduced - y))), float(np.max(np.abs(explicit - y)))
    array("R08_unreduced_6_3", unreduced, 16000)
    array("R08_explicit_coefficients", explicit, 16000)
    check("R08", gcd_error < 1e-12 and filter_error < 1e-12,
          "6/3 agrees with2/1; explicit fixed coefficients agree with default Kaiser design within1e-12",
          {"gcd_max_absolute_difference": gcd_error, "explicit_filter_max_absolute_difference": filter_error})

    filter_stats = [{"taps": len(h), "dc_sum": float(h.sum()), "symmetry_max_error": float(np.max(np.abs(h - h[::-1]))),
                     "all_finite": bool(np.isfinite(h).all())} for h in [taps2, taps3]]
    check("R09", all(row["all_finite"] and abs(row["dc_sum"] - 1) < 1e-12 and row["symmetry_max_error"] < 1e-12 for row in filter_stats),
          "41/61-tap filters are finite, symmetric and have DC sum1 within1e-12", filter_stats)

    report = {
        "kind": "actual_scipy_resampling_on_original_signals", "schema_version": 1,
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "device": "cpu"},
        "identity": {"script_sha256": digest(Path(__file__).read_bytes()), "spec_sha256": digest(spec.read_bytes()),
                     "source_manifest_sha256": digest(source_manifest.read_bytes()), "source_wav_sha256": entry["sha256"],
                     "scipy_signaltools_sha256": digest(Path(inspect.getsourcefile(resample_poly)).read_bytes())},
        "settings": {"axis": 0, "window": ["kaiser", 5.0], "padtype": "constant except R06 line control", "cval": 0, "dtype": "float64"},
        "files": files, "checks": checks, "passed": all(c["passed"] for c in checks),
        "auditory_review": False, "model_run": False,
        "limits": ["No real speech or ASR quality evaluated", "NumPy/SciPy reference environment differs from the Whisper bridge environment",
                   "FIR implementation dependencies and compiled kernel not fully audited", "Boundary and interior errors are separate"]}
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(checks), "passed": report["passed"], "files": len(files), "output": str(args.out)}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
