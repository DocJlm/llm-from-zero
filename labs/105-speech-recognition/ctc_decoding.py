"""Original, bounded CTC prefix-mass demonstration. No acoustic or language model."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

import numpy as np
from ctc_math import validate, logsumexp, collapse, enumerate_paths, minimum_steps

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(name + " must be a positive non-bool integer")


def prefix_decode(log_probs, beam_width=None, max_prefixes=100000):
    lp, _ = validate(log_probs, [])
    if beam_width is not None:
        positive_integer(beam_width, "beam_width")
    positive_integer(max_prefixes, "max_prefixes")
    states = {(): (0.0, -math.inf)}  # [blank-ending mass, nonblank-ending mass]
    history = []
    for t, row in enumerate(lp):
        next_states = {}

        def add(prefix, end_kind, mass):
            if mass == -math.inf:
                return
            target = next_states.setdefault(prefix, [-math.inf, -math.inf])
            target[end_kind] = logsumexp([target[end_kind], mass])

        for prefix, (blank_mass, nonblank_mass) in states.items():
            total = logsumexp([blank_mass, nonblank_mass])
            add(prefix, 0, total + row[0])
            for k in range(1, len(row)):
                if prefix and k == prefix[-1]:
                    add(prefix, 1, nonblank_mass + row[k])  # collapse this repeat
                    add(prefix + (k,), 1, blank_mass + row[k])  # a new repeated label
                else:
                    add(prefix + (k,), 1, total + row[k])
        ranked = sorted(next_states, key=lambda p: (-logsumexp(next_states[p]), p))
        mass_before = math.fsum(math.exp(logsumexp(v)) for v in next_states.values())
        kept = ranked if beam_width is None else ranked[:beam_width]
        if len(kept) > max_prefixes:
            raise ValueError("Retained prefix count exceeds this teaching limit")
        states = {p: tuple(next_states[p]) for p in kept}
        history.append({
            "time": t, "generated_prefixes": len(ranked), "retained_prefixes": len(states),
            "mass_before_pruning": mass_before,
            "mass_after_pruning": math.fsum(math.exp(logsumexp(v)) for v in states.values()),
            "states": [{"prefix": list(p), "blank_mass": math.exp(v[0]),
                        "nonblank_mass": math.exp(v[1]), "total_mass": math.exp(logsumexp(v))}
                       for p, v in states.items()],
        })
    distribution = {p: math.exp(logsumexp(v)) for p, v in states.items()}
    # Keep the log-domain ranking; exponentiated display masses can underflow.
    best = next(iter(states))
    return {"best": best, "best_log_mass": logsumexp(states[best]),
            "distribution": distribution, "trace": history,
            "beam_width": beam_width, "renormalized_after_pruning": False}


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def serialize(result):
    return {**result, "best": list(result["best"]),
            "distribution": [{"prefix": list(p), "retained_mass": v}
                             for p, v in result["distribution"].items()]}


def run(output):
    if output.exists():
        raise FileExistsError("Choose a new output directory; preserve frozen runs")
    receipt_path = ROOT / "research/asr-ctc-source-acceptance-v1.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    source_names = ["labs/105-speech-recognition/ctc_math.py",
                    "labs/105-speech-recognition/results/ctc-v1/report.json",
                    "labs/105-speech-recognition/results/ctc-v1/authored-inputs.json",
                    "labs/105-speech-recognition/results/ctc-v1/enumerated-paths.json"]
    reused = []
    for name in source_names:
        record = next(r for r in receipt["files"] if r["path"] == name)
        actual = identity(ROOT / name)
        if actual != record:
            raise ValueError("Frozen input changed: " + name)
        reused.append(record)
    old_inputs = json.loads((HERE / "results/ctc-v1/authored-inputs.json").read_text(encoding="utf-8"))
    old_paths = json.loads((HERE / "results/ctc-v1/enumerated-paths.json").read_text(encoding="utf-8"))
    p = np.array(old_inputs["P"])
    old_oracle = {}
    for path in old_paths:
        key = tuple(path["label"])
        old_oracle[key] = old_oracle.get(key, 0) + path["probability"]
    checks, saved = [], {}

    def check(name, ok, observed):
        checks.append({"id": name, "passed": bool(ok), "observed": observed})

    full = prefix_decode(np.log(p))
    error = max(abs(full["distribution"][k] - v) for k, v in old_oracle.items())
    check("D01", set(full["distribution"]) == set(old_oracle) and len(old_oracle) == 9
          and error < 1e-12 and abs(sum(full["distribution"].values()) - 1) < 1e-12,
          {"labels": len(old_oracle), "total_mass": sum(full["distribution"].values()),
           "max_oracle_error": error})
    saved["old_three_step_full"] = serialize(full)
    pair = np.array(old_inputs["greedy_counterexample"])
    pair_full = prefix_decode(np.log(pair))
    pair_one = prefix_decode(np.log(pair), 1)
    pair_two = prefix_decode(np.log(pair), 2)
    check("D02", pair_full["best"] == pair_two["best"] == (1,)
          and pair_one["best"] == () and collapse(np.argmax(pair, axis=1)) == ()
          and abs(pair_full["distribution"][(1,)] - .64) < 1e-12
          and abs(pair_one["distribution"][()] - .36) < 1e-12,
          {"full_best": pair_full["best"], "full_best_mass": pair_full["distribution"][(1,)],
           "beam1_best": pair_one["best"], "beam1_retained_mass": pair_one["distribution"][()],
           "beam2_best": pair_two["best"]})
    saved["two_step_beam1"] = serialize(pair_one)
    saved["two_step_beam2"] = serialize(pair_two)
    different = np.array([[.1, .8, .1], [.25, .35, .4]])
    _, different_oracle = enumerate_paths(different)
    different_full = prefix_decode(np.log(different))
    different_one = prefix_decode(np.log(different), 1)
    frame_path = tuple(int(k) for k in np.argmax(different, axis=1))
    different_error = max(abs(different_full["distribution"][k] - v)
                          for k, v in different_oracle.items())
    check("D03", collapse(frame_path) == (1, 2) and different_one["best"] == (1,)
          and different_full["best"] == (1,) and different_error < 1e-12
          and abs(different_oracle[(1,)] - .515) < 1e-12
          and abs(different_one["distribution"][(1,)] - .48) < 1e-12,
          {"author_probabilities": different.tolist(), "frame_path": frame_path,
           "frame_label": collapse(frame_path),
           "frame_path_probability": math.prod(float(different[t, k]) for t, k in enumerate(frame_path)),
           "exact_best_label": different_full["best"], "exact_label_mass": different_oracle[(1,)],
           "beam1_best": different_one["best"], "retained_label_mass": different_one["distribution"][(1,)],
           "renormalizing_single_survivor_would_give":
               different_one["distribution"][(1,)] / sum(different_one["distribution"].values()),
           "oracle_error": different_error})
    saved["different_beam1"] = serialize(different_one)
    saved["different_full"] = serialize(different_full)
    two_steps = prefix_decode(np.log(p[:2]))
    check("D04", (1, 1) not in two_steps["distribution"]
          and abs(full["distribution"][(1, 1)] - .06) < 1e-12
          and all(minimum_steps(label) <= 3 for label in full["distribution"]),
          {"repeat_after_two_steps_present": (1, 1) in two_steps["distribution"],
           "repeat_after_three_steps": full["distribution"][(1, 1)]})
    tie = np.full((2, 3), 1 / 3)
    tie_one = prefix_decode(np.log(tie), 1)
    repeated_tie = prefix_decode(np.log(tie), 1)
    _, tie_oracle = enumerate_paths(tie)
    check("D05", tie_one == repeated_tie and tie_one["best"] == ()
          and abs(tie_one["distribution"][()] - 1 / 9) < 1e-12
          and tie_oracle[(1,)] > tie_one["distribution"][()],
          {"tie_break": "descending mass then integer prefix lexicographic order",
           "beam1_best": tie_one["best"], "retained_mass": tie_one["distribution"][()],
           "exact_label1_mass": tie_oracle[(1,)]})
    saved["tie_beam1"] = serialize(tie_one)
    rejected = []
    for width in [0, -1, 1.5, True]:
        try:
            prefix_decode(np.log(p), width)
        except ValueError as e:
            rejected.append({"beam_width": width, "error": str(e)})
    for width, cap in [(None, 0), (None, 1)]:
        try:
            prefix_decode(np.log(p), width, cap)
        except ValueError as e:
            rejected.append({"beam_width": width, "max_prefixes": cap, "error": str(e)})
    limited = prefix_decode(np.log(p), 1, 1)
    check("D06", len(rejected) == 6 and len(limited["distribution"]) == 1,
          {"rejected": rejected, "bounded_beam1_retained": len(limited["distribution"])})
    output.mkdir(parents=True)
    (output / "prefix-traces.json").write_text(
        json.dumps(saved, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "authored-inputs.json").write_text(json.dumps({
        "origin": "author_probability_tables_not_acoustic_output",
        "old_table": p.tolist(), "old_two_step": pair.tolist(),
        "new_beam1_contrast": different.tolist(), "new_tie_case": tie.tolist(),
        "label_meaning": {"0": "blank", "1": "看", "2": "书"},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {
        "kind": "author_CTC_prefix_mass_and_pruning",
        "environment": {"python": platform.python_version(), "numpy": np.__version__},
        "source_receipt": identity(receipt_path), "frozen_inputs_reused": reused,
        "implementation": [identity(HERE / n) for n in
                           ["CTC_DECODING_SPEC_V1.md", "ctc_decoding.py"]],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "artifacts": [identity(p) for p in sorted(output.iterdir())],
        "not_run": ["original12checkCTCprobe", "acoustic_model", "language_model",
                    "ASR", "GPU", "training"],
    }
    (output / "report.json").write_text(json.dumps(
        report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "total": len(checks)}))
    if report["passed"] != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/ctc-decoding-v1")
    run(parser.parse_args().output.resolve())
