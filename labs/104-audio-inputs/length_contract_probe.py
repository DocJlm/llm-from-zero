"""Read frozen evidence and evaluate authored length/mask/record examples.

No frontend, resampler, model, tokenizer, GPU worker or ASR metric library runs.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import numpy as np

REPORT_HASHES = {
    "frontend-v1": "4415d1759dfff1e7f2878deed464fa674a066528a320a2e8cebdfd0519e0a312",
    "resample-frontend-v1": "863d34c3d98d501fa8e731a832ea3bbdd00d40a3fbfc51a16ce72e634bae5386",
}
AUTHORED = {
    "attention": {"query": [1, 0], "key": [1, 2, 0, 0], "value": [10, 20, 0, 0],
                  "key_valid": [True, True, False, False], "query_valid": [True, False]},
    "pool": {"values": [[2], [4], ["NaN"], ["NaN"]], "valid": [True, True, False, False]},
    "shard_scenario": {
        "kind": "authored_scenario_not_gpu_logs",
        "planned_seconds": {"a": 1, "b": 2, "c": 4, "d": 8},
        "assumed_wall_seconds": 5, "run_id": "author-run", "condition_id": "author-fixed",
        "attempts": [
            {"item_id": "a", "attempt": 1, "status": "ok"},
            {"item_id": "b", "attempt": 1, "status": "oom"},
            {"item_id": "b", "attempt": 2, "status": "ok"},
            {"item_id": "c", "attempt": 1, "status": "ok"},
        ],
    },
    "metric_counts": {"reference_units": [2, 8], "errors": [1, 1],
                      "over_100_case": {"S": 2, "D": 0, "I": 4, "N": 2}},
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected):
    require(np.allclose(actual, expected, rtol=0, atol=1e-12), "Numerical expectation mismatch")


def rejected(fn, kind=ValueError):
    try:
        fn()
    except kind as error:
        return {"type": type(error).__name__, "message": str(error)}
    raise AssertionError("Expected rejection")


def masked_attention(query, keys, values, key_valid):
    require(key_valid.dtype == np.bool_ and key_valid.shape == keys.shape, "Key mask contract")
    require(bool(key_valid.any()), "No valid keys")
    scores = query[:, None] * keys[None, :]  # scalar head, sqrt(d)=1
    scores = np.where(key_valid[None, :], scores, -np.inf)
    weights = np.exp(scores - scores.max(axis=1, keepdims=True))
    weights /= weights.sum(axis=1, keepdims=True)
    return weights @ values, weights


def masked_mean(values, valid):
    require(values.ndim == 2 and valid.dtype == np.bool_ and valid.shape == (len(values),), "Pool axes/mask")
    require(bool(valid.any()), "No valid positions")
    require(bool(np.isfinite(values[valid]).all()), "Nonfinite valid value")
    return np.where(valid[:, None], values, 0).sum(axis=0) / valid.sum()


def validate_waveform(wave, metadata):
    require(wave.ndim == 1 and wave.dtype == np.dtype("float32"), "Expected one-dimensional float32")
    require(bool(np.isfinite(wave).all()), "Nonfinite waveform")
    require(type(metadata.get("sample_rate_hz")) is int and metadata["sample_rate_hz"] == 16000,
            "Explicit sample rate must be16000")
    require(type(metadata.get("channels")) is int and metadata["channels"] == 1, "Expected mono")
    require(metadata.get("layout") == "time", "Expected time axis")
    require(type(metadata.get("sample_frames")) is int and metadata["sample_frames"] == len(wave),
            "Declared sample count mismatch")
    require(len(wave) >= 201, "This frontend profile requires at least201 samples")
    return True


def merge_scenario(records, plan, run_id, condition_id):
    latest, seen = {}, set()
    for record in records:
        require(record["run_id"] == run_id and record["condition_id"] == condition_id, "Mixed run/condition")
        item, attempt = record["item_id"], record["attempt"]
        require(item in plan, "Unknown item")
        require(type(attempt) is int and attempt > 0, "Invalid attempt")
        require((item, attempt) not in seen, "Duplicate item/attempt")
        require(record["status"] in {"ok", "error", "oom", "timeout", "not_run"}, "Invalid status")
        seen.add((item, attempt))
        if item not in latest or attempt > latest[item]["attempt"]:
            latest[item] = record
    success = sorted(item for item, row in latest.items() if row["status"] == "ok")
    missing = sorted(set(plan) - set(latest))
    return {"selected": latest, "successful_ids": success, "missing_ids": missing,
            "successful_seconds": sum(plan[item] for item in success),
            "planned_seconds": sum(plan.values()), "successful_count": len(success),
            "planned_count": len(plan), "complete": len(success) == len(plan)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    reports = {}
    for directory, expected in REPORT_HASHES.items():
        data = (args.results_root / directory / "report.json").read_bytes()
        require(sha(data) == expected, "Frozen report changed: " + directory)
        reports[directory] = json.loads(data)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "authored-cases.json").write_text(json.dumps(AUTHORED, indent=2)+"\n", "utf-8")
    checks, sources, masks, waves, traces = [], [], {}, {}, []

    def case(case_id, expected, fn):
        try:
            checks.append({"id": case_id, "expected": expected, "observed": fn(), "passed": True})
        except Exception as error:
            checks.append({"id": case_id, "expected": expected, "passed": False,
                           "error": {"type": type(error).__name__, "message": str(error)}})

    def l01():
        counts = []
        for policy in ["center", "whole_window", "overlap"]:
            name = f"arrays/F13_{policy}_mask.npz"
            identity = next(f for f in reports["frontend-v1"]["files"] if f["path"] == name)
            path = args.results_root / "frontend-v1" / name
            data = path.read_bytes()
            require(len(data) == identity["bytes"] and sha(data) == identity["sha256"], "Mask file hash")
            with np.load(path, allow_pickle=False) as archive:
                values = archive["values"]
            require(sha(values.tobytes()) == identity["array_sha256"] and values.dtype == np.bool_
                    and values.shape == (3000,), "Mask array identity")
            masks[policy] = values
            counts.append(int(values.sum()))
            sources.append({"path": path.as_posix(), "sha256": sha(data)})
        require(counts == [100, 97, 102], "Three stored policies")
        return {"read_saved_mask_counts": counts, "frontend_rerun": False}

    def l02():
        length = len(masks["center"])
        stage1 = [{j-1, j, j+1} for j in range(length)]
        supports, padded = [], []
        for j in range((length+1)//2):
            raw, external_pad = set(), False
            for previous in [2*j-1, 2*j, 2*j+1]:
                if 0 <= previous < length:
                    raw.update(stage1[previous])
                else:
                    external_pad = True
            external_pad |= any(index < 0 or index >= length for index in raw)
            supports.append({index for index in raw if 0 <= index < length})
            padded.append(external_pad)
            if 1 <= j < (length+1)//2-1:
                require(raw == set(range(2*j-2, 2*j+3)), "Interior support set")
        all_center = np.array([not pad and all(masks["center"][i] for i in row)
                               for row, pad in zip(supports, padded)])
        all_whole = np.array([not pad and all(masks["whole_window"][i] for i in row)
                              for row, pad in zip(supports, padded)])
        any_center = np.array([any(masks["center"][i] for i in row) for row in supports])
        counts = [int(all_center.sum()), int(all_whole.sum()), int(any_center.sum())]
        require(counts == [48, 47, 51], "Propagated policy counts")
        np.savez_compressed(args.out/"authored-convolution-masks.npz",
                            all_center=all_center, all_whole=all_whole, any_center=any_center)
        return {"geometric_output_length": len(supports), "simple_prefix_length": math.ceil(100/2),
                "counts_all_center_all_whole_any_center": counts,
                "first_last_all_center": np.flatnonzero(all_center)[[0, -1]].tolist(),
                "first_last_all_whole": np.flatnonzero(all_whole)[[0, -1]].tolist(),
                "boundary_supports": [{"output": j, "real_frame_indices": sorted(supports[j]),
                                      "touches_conv_padding": padded[j]} for j in [0, 1, 48, 49, 50]],
                "neural_model_executed": False}

    def l03():
        inputs = AUTHORED["attention"]
        q, k, v = (np.array(inputs[name], dtype=float) for name in ["query", "key", "value"])
        valid = np.array(inputs["key_valid"])
        masked, weights = masked_attention(q, k, v, valid)
        plain, _ = masked_attention(q, k, v, np.ones_like(valid))
        reference = (10*math.e + 20*math.e**2)/(math.e+math.e**2)
        close(masked, [reference, 15])
        require(plain[0] < masked[0], "Invalid keys dilute this example")
        query_valid = np.array(inputs["query_valid"])
        query_zeroed = np.where(query_valid, masked, 0)
        close(masked_mean(masked[:, None], query_valid), [reference])
        error = rejected(lambda: masked_attention(q, k, v, np.zeros_like(valid)))
        return {"unmasked_outputs": plain.tolist(), "key_masked_outputs": masked.tolist(),
                "weights": weights.tolist(), "query_masked_outputs": query_zeroed.tolist(),
                "pool_over_all_queries_after_zeroing": float(query_zeroed.mean()),
                "pool_only_valid_queries": reference, "all_keys_invalid": error}

    def l04():
        values = np.array(AUTHORED["pool"]["values"], dtype=float)
        valid = np.array(AUTHORED["pool"]["valid"])
        result = masked_mean(values, valid)
        close(result, [3])
        multiplication_has_nan = bool(np.isnan(values*valid[:, None]).any())
        require(multiplication_has_nan, "0*NaN remainsNaN")
        return {"where_then_mean": result.tolist(), "multiply_zero_still_nan": multiplication_has_nan,
                "empty_rejected": rejected(lambda: masked_mean(values, np.zeros(4, dtype=bool))),
                "nonbool_rejected": rejected(lambda: masked_mean(values, np.array([1, 1, 0, 0]))),
                "shape_rejected": rejected(lambda: masked_mean(values, np.ones(3, dtype=bool)))}

    def l05():
        bridge = reports["resample-frontend-v1"]
        require(bridge["passed"] and len(bridge["records"]) == 4, "Frozen bridge status")
        for record in bridge["records"]:
            path = args.results_root / "resample-frontend-v1" / record["path"]
            data = path.read_bytes()
            require(len(data) == record["bytes"] and sha(data) == record["sha256"], "Bridge file identity")
            with np.load(path, allow_pickle=False) as archive:
                waveform, raw, padded = (archive[k] for k in ["waveform", "raw_mel", "padded_mel"])
            for values, key in [(waveform, "converted_waveform_sha256"), (raw, "raw_mel_sha256"),
                                (padded, "padded_mel_sha256")]:
                require(sha(values.tobytes()) == record[key] and values.dtype == np.float32
                        and np.isfinite(values).all(), "Bridge array identity/finite/dtype")
            require(len(waveform) == record["valid_sample_frames"] and raw.shape == (80, 100)
                    and padded.shape == (80, 3000), "Recorded length/shape")
            waves[record["id"]] = waveform
            traces.append({
                "id": record["id"], "origin": "read_saved_actual_processing_output",
                "source_npz_sha256": sha(data), "resampled_source_file_sha256": record["source_file_sha256"],
                "resampled_source_array_sha256": record["source_array_sha256"],
                "resample_report_sha256": bridge["source_report_sha256"],
                "frontend_loader_sha256": bridge["frontend_loader_sha256"],
                "prepared_waveform": {"sha256": record["converted_waveform_sha256"], "dtype": waveform.dtype.str,
                                      "layout": "time", "channels": 1, "sample_rate_hz": 16000,
                                      "sample_frames": len(waveform), "valid_duration_seconds": len(waveform)/16000},
                "features": {"raw_shape": list(raw.shape), "padded_shape": list(padded.shape),
                             "raw_sha256": record["raw_mel_sha256"], "padded_sha256": record["padded_mel_sha256"],
                             "padding_policy": "pad_waveform_to480000_before_frontend",
                             "valid_frame_policy": "not_assigned_by_shape", "encoder_or_asr_run": False},
            })
            sources.append({"path": path.as_posix(), "sha256": sha(data)})
        (args.out/"saved-input-traces.json").write_text(json.dumps(traces, indent=2)+"\n", "utf-8")
        return {"records": len(traces), "valid_sample_frames": [len(w) for w in waves.values()],
                "raw_time_frames": 100, "padded_time_frames": 3000, "processing_rerun": False}

    def l06():
        accepted = []
        for item, wave in waves.items():
            meta = {"sample_rate_hz": 16000, "channels": 1, "layout": "time", "sample_frames": len(wave)}
            validate_waveform(wave, meta)
            accepted.append(item)
        wave = np.arange(201, dtype=np.float32) / 201
        meta = {"sample_rate_hz": 16000, "channels": 1, "layout": "time", "sample_frames": 201}
        bads = [
            ("wrong_rate", wave, dict(meta, sample_rate_hz=8000)),
            ("two_dimensions", wave[None, :], meta),
            ("float64", wave.astype(np.float64), meta), ("int16", wave.astype(np.int16), meta),
            ("nan", np.full(201, np.nan, dtype=np.float32), meta),
            ("inf", np.full(201, np.inf, dtype=np.float32), meta),
            ("empty", wave[:0], dict(meta, sample_frames=0)),
            ("short200", wave[:200], dict(meta, sample_frames=200)),
            ("length_lie", wave, dict(meta, sample_frames=202)),
            ("stereo_claim", wave, dict(meta, channels=2)),
        ]
        errors = [{"condition": name, "error": rejected(lambda w=w, m=m: validate_waveform(w, m))}
                  for name, w, m in bads]
        require(len(accepted) == 4 and len(errors) == 10, "Contract case coverage")
        return {"saved_records_accepted": accepted, "author_errors_rejected": errors,
                "limit": "Does not prove metadata truth or signal semantics"}

    def l07():
        s = AUTHORED["shard_scenario"]
        records = [dict(r, run_id=s["run_id"], condition_id=s["condition_id"]) for r in s["attempts"]]
        def merge(rows):
            return merge_scenario(rows, s["planned_seconds"], s["run_id"], s["condition_id"])
        summary = merge(records)
        require(summary["successful_count"] == 3 and summary["successful_seconds"] == 7
                and summary["missing_ids"] == ["d"] and not summary["complete"], "Scenario coverage")
        rate = summary["successful_seconds"]/s["assumed_wall_seconds"]
        close(rate, 1.4)
        return {"origin": s["kind"], "all_attempts": records, "summary": summary,
                "assumed_wall_seconds": s["assumed_wall_seconds"], "derived_audio_seconds_per_wall_second": rate,
                "duplicate_rejected": rejected(lambda: merge(records+[dict(records[0])])),
                "unknown_rejected": rejected(lambda: merge(records+[dict(records[0], item_id="x")])),
                "mixed_condition_rejected": rejected(lambda: merge(records+[dict(records[0], condition_id="other")]))}

    def l08():
        inputs = AUTHORED["metric_counts"]
        references, errors = np.array(inputs["reference_units"]), np.array(inputs["errors"])
        macro = float(np.mean(errors/references))
        micro = float(errors.sum()/references.sum())
        close([macro, micro], [.3125, .2])
        c = inputs["over_100_case"]
        over = (c["S"]+c["D"]+c["I"])/c["N"]
        close(over, 3)
        return {"macro_error_rate": macro, "aggregate_error_rate": micro, "over100_error_rate": over,
                "zero_reference_policy": "report_insertions_separately_no_division",
                "ASR_or_edit_distance_executed": False}

    cases = [
        ("Saved masks100/97/102", l01), ("Geometry counts48/47/51 versusprefix50", l02),
        ("Key mask excludes keys but invalidquery remains15", l03), ("Masked mean3; 0*NaN invalid", l04),
        ("Four frozen trace identities and effective lengths", l05),
        ("Four accepted saved waveforms; ten authored contract rejections", l06),
        ("Authored3of4 IDs,7of15s; assumed5s yields1.4; rejectmixed/duplicate", l07),
        ("Macro31.25%,aggregate20%,insertionexample300%", l08),
    ]
    for i, (expected, fn) in enumerate(cases, 1):
        case(f"L{i:02}", expected, fn)
    files = [{"path": p.name, "bytes": p.stat().st_size, "sha256": sha(p.read_bytes())}
             for p in sorted(args.out.iterdir())]
    report = {
        "kind": "saved_evidence_and_authored_length_contract_cases",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "numpy": np.__version__},
        "report_sources": REPORT_HASHES, "read_saved_files": sources,
        "author_sources": {name: sha(Path(__file__).with_name(name).read_bytes())
                           for name in ["length_contract_probe.py", "LENGTH_CONTRACT_SPEC_V1.md"]},
        "checks": checks, "files": files, "passed": all(c["passed"] for c in checks),
        "limits": ["No resampling/frontend/model/GPU rerun", "L07 is authored data, not performance evidence",
                   "Convolution supports are local geometry, not post-Attention dependency",
                   "Masks are not passed to the fixed Whisper encoder"],
    }
    (args.out/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", "utf-8")
    print(json.dumps({"groups": len(checks), "passed": report["passed"], "output": str(args.out)}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
