"""Export small, hash-checked Lab104 excerpts and original WAVs for the book UI.

Reads saved evidence only. No resampling, frontend, model, or experiment rerun.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/104-audio-inputs"
PUBLIC = ROOT / "docs/public/labs/104-audio"
OUTPUT = ROOT / "docs/.vitepress/theme/data/audio-input-examples.json"
RECEIPT = ROOT / "research/audio-inputs-interaction-source-v1.json"
used = {}


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def read(path):
    used[path.relative_to(ROOT).as_posix()] = identity(path)
    return json.loads(path.read_text("utf-8"))


def verify(entry):
    actual = identity(ROOT / entry["path"])
    assert actual == {k: entry[k] for k in ["path", "bytes", "sha256"]}, entry["path"]


def remember(path):
    info = identity(path)
    used[info["path"]] = info
    return info


def main():
    # Receipts also include mutable prose: only freeze the original lab artifacts here.
    for name in ["material-freeze", "frontend-acceptance", "representations-acceptance",
                 "codec-acceptance", "length-contract-acceptance"]:
        receipt = read(ROOT / f"research/audio-inputs-{name}-v1.json")
        for entry in receipt["files"]:
            if entry["path"].startswith("labs/104-audio-inputs/") and not entry["path"].endswith(("README.md", "DESIGN.md")):
                verify(entry)
    materials = read(LAB / "materials/reference-v1/manifest.json")
    base = read(LAB / "results/reference-v1/checks.json")
    resample = read(LAB / "results/resample-v1/report.json")
    frontend = read(LAB / "results/frontend-v1/report.json")
    bridge = read(LAB / "results/resample-frontend-v1/report.json")
    codec = read(LAB / "results/codec-v1/report.json")
    codec_cases = read(LAB / "results/codec-v1/authored-cases.json")
    length = read(LAB / "results/length-contract-v1/report.json")
    traces = read(LAB / "results/length-contract-v1/saved-input-traces.json")
    extra = read(ROOT / "research/audio-inputs-frontend-numerical-extracts-v1.json")
    assert all(r["passed"] for r in [base, resample, frontend, bridge, length])
    assert codec["all_expectations_met"]
    base_checks = {c["id"]: c["observed"] for c in base["checks"]}
    res_checks = {c["id"]: c["observed"] for c in resample["checks"]}
    code_checks = {c["id"]: c["observed"] for c in codec["checks"]}
    len_checks = {c["id"]: c["observed"] for c in length["checks"]}
    PUBLIC.mkdir(parents=True, exist_ok=True)
    audio, published = {}, []

    def copy_audio(key, source, label, expected_sha):
        src = remember(source)
        assert src["sha256"] == expected_sha
        with wave.open(str(source), "rb") as stream:
            assert stream.getsampwidth() == 2 and stream.getcomptype() == "NONE"
            rate, channels, frames = stream.getframerate(), stream.getnchannels(), stream.getnframes()
            payload = stream.readframes(frames)
        values = np.frombuffer(payload, dtype="<i2").reshape(-1, channels)
        target = PUBLIC / (key + ".wav")
        target.write_bytes(source.read_bytes())
        dst = identity(target)
        assert src["sha256"] == dst["sha256"]
        published.append(dst)
        audio[key] = {
            "label": label, "url": "/labs/104-audio/" + target.name, "source": src,
            "sample_rate_hz": rate, "channels": channels, "sample_frames": frames,
            "duration_seconds": frames / rate, "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "preview_layout": "time,channel", "preview_start_sample": 0,
            "preview_samples": (values[:64].astype(float) / 32768).tolist(),
        }

    names = {
        "tone_1k_16k": "原1 kHz音调 · 16 kHz标签",
        "relabel_8k": "相同样本 · 改为8 kHz标签",
        "alias_3k_8k": "3 kHz余弦按8 kHz采样",
        "alias_5k_8k": "5 kHz余弦按8 kHz采样",
        "stereo_opposed": "左右反相的双声道原件",
        "mono_mean": "左右等权平均后的单声道",
    }
    for key, label in names.items():
        entry = next(f for f in materials["files"] if f["id"] == key)
        copy_audio(key, LAB/"materials/reference-v1"/entry["path"], label, entry["sha256"])
    for key, label in [
        ("R03_source_48k", "原48 kHz混合音"),
        ("R03_naive_16k", "直接每3点取1点"),
        ("R03_filtered_16k", "固定滤波后降至16 kHz"),
    ]:
        entry = next(f for f in resample["files"] if f["path"] == "wav/"+key+".wav")
        copy_audio(key, LAB/"results/resample-v1"/entry["path"], label, entry["sha256"])

    clips = {}
    for name, rate in [("R03_input_48k", 48000), ("R03_naive_16k", 16000), ("R03_filtered_16k", 16000)]:
        source = LAB/"results/resample-v1/arrays"/(name+".npy")
        entry = next(f for f in resample["files"] if f["path"] == "arrays/"+name+".npy")
        assert remember(source)["sha256"] == entry["sha256"]
        values = np.load(source, allow_pickle=False)
        assert hashlib.sha256(values.tobytes()).hexdigest() == entry["array_sha256"]
        start, count = rate//50, rate//125 + 1  #20ms through28ms, inclusive endpoint
        clips[name] = {"start_seconds": .02, "last_seconds": .028, "sample_rate_hz": rate,
                       "start_sample": start, "values": values[start:start+count].tolist()}

    masks = {}
    for policy in ["center", "whole_window", "overlap"]:
        relative = f"arrays/F13_{policy}_mask.npz"
        entry = next(f for f in frontend["files"] if f["path"] == relative)
        source = LAB/"results/frontend-v1"/relative
        assert remember(source)["sha256"] == entry["sha256"]
        with np.load(source, allow_pickle=False) as values:
            mask = values["values"]
        assert hashlib.sha256(mask.tobytes()).hexdigest() == entry["array_sha256"]
        masks[policy] = {"count": int(mask.sum()), "valid_indices": np.flatnonzero(mask).tolist(),
                         "total_positions": len(mask)}
    data = {
        "kind": "lab104_saved_evidence_and_authored_browser_examples",
        "audio": audio,
        "timing": base_checks["B02_rate_label"],
        "alias": base_checks["B03_alias"],
        "channels": base_checks["B04_downmix"],
        "resample": {"observed": res_checks["R03"], "clips": clips,
                     "naive_1k_amplitude": extra["naive_interior_1k_amplitude"],
                     "plot_note": "Saved float64 array excerpt; audio player uses saved PCM16 counterpart"},
        "mel": {"selected_filter_rows": extra["selected_filter_rows"],
                "filter_asset_sha256": extra["filter_asset_sha256"],
                "actual_tone_range": extra["actual_tone_mel_range"],
                "actual_banks": frontend["checks"][0]["observed"],
                "authored_matrix": [[.5, .5, 0, 0], [0, 0, .5, .5]]},
        "codec": {"authored_target": codec_cases["target"], "authored_codebooks": codec_cases["codebooks"],
                  "saved_rvq_steps": code_checks["Q01"], "counterexample": code_checks["Q02"],
                  "rates": code_checks["Q03"], "packing": code_checks["Q04"],
                  "container_24k": code_checks["Q06"], "container_48k": code_checks["Q07"]},
        "masks": {"saved_policies": masks, "saved_conv_geometry": len_checks["L02"],
                  "authored_attention": len_checks["L03"], "authored_pool": len_checks["L04"]},
        "traces": traces,
        "frontend_mel_difference": bridge["naive_vs_filtered_mel_max_difference"],
        "limits": ["No frontend or neural model runs in the browser",
                   "Dynamic controls are authored arithmetic; source observations remain fixed",
                   "Audio previews are original saved lab material, not speech or codec output"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n", "utf-8")
    notice = PUBLIC/"ORIGIN.md"
    notice.write_text("# Lab104原创音频\n\n这些WAV逐字节复制自Lab104的原创材料/实际重采样输出，无人的语音。保留原PCM16格式；未进行听感评测。图表所用浮点数组和播放器PCM16副本分开注明。\n\n来源文件、SHA及导出关系见research/audio-inputs-interaction-source-v1.json；导出脚本scripts/build-audio-input-examples.py不运行模型或重采样。授权沿用本项目LICENSE（CC-BY-NC-SA-4.0）；不包含上游论文、代码或第三方音频快照。\n", "utf-8")
    receipt = {
        "kind": "lab104_ui_data_and_original_audio_export", "builder": identity(Path(__file__)),
        "sources": list(used.values()), "data": identity(OUTPUT), "audio": published, "notice": identity(notice),
        "audio_files": len(audio), "models_run": False, "processing_rerun": False, "auditory_review": False,
    }
    RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", "utf-8")
    print(json.dumps({"data_bytes": OUTPUT.stat().st_size, "audio_files": len(audio),
                      "sources": len(used), "receipt": RECEIPT.relative_to(ROOT).as_posix()}))


if __name__ == "__main__":
    main()
