"""Authored transcript/coverage fixtures, never ASR or hardware measurements."""
import argparse
import copy
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import sys
import unicodedata

import regex
from asr_metrics import (align_units, corpus_score, evaluate_manifest,
                         boundary_errors, summarize_intervals)

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MANIFEST = ROOT / "research/manifests/multimodal-asr-whisper-code-v1.json"
SOURCE = ROOT / ".references/multimodal-audio/whisper/code"


def identity(path):
    b = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def all_alignments_oracle(reference, hypothesis):
    """Enumerate every alignment step sequence; no DP table or cached recurrence."""
    if max(len(reference), len(hypothesis)) > 3:
        raise ValueError("Exhaustive oracle is intentionally limited to length3")
    leaves = []

    def walk(i, j, s, d, ins):
        if i == len(reference) and j == len(hypothesis):
            leaves.append((s, d, ins))
            return
        if i < len(reference) and j < len(hypothesis):
            walk(i + 1, j + 1, s + (reference[i] != hypothesis[j]), d, ins)
        if i < len(reference):
            walk(i + 1, j, s, d + 1, ins)
        if j < len(hypothesis):
            walk(i, j + 1, s, d, ins + 1)
    walk(0, 0, 0, 0, 0)
    best = min(sum(x) for x in leaves)
    return best, sorted({x for x in leaves if sum(x) == best}), len(leaves)


def verify_script(reference, hypothesis, alignment):
    """Independently consume input and rebuild output from the saved edit script."""
    i, j, cost, output = 0, 0, 0, []
    counts = {"equal": 0, "substitute": 0, "delete": 0, "insert": 0}
    for step in alignment["script"]:
        op = step["op"]
        counts[op] += 1
        if op != "insert":
            assert step["reference_index"] == i and step["reference_unit"] == reference[i]
            i += 1
        else:
            assert step["reference_index"] is None and step["reference_unit"] is None
        if op != "delete":
            assert step["hypothesis_index"] == j and step["hypothesis_unit"] == hypothesis[j]
            output.append(step["hypothesis_unit"])
            j += 1
        else:
            assert step["hypothesis_index"] is None and step["hypothesis_unit"] is None
        if op == "equal":
            assert step["reference_unit"] == step["hypothesis_unit"]
        else:
            cost += 1
    assert i == len(reference) and j == len(hypothesis) and output == hypothesis
    assert cost == alignment["distance"] == alignment["S"] + alignment["D"] + alignment["I"]
    assert [counts[k] for k in ["substitute", "delete", "insert", "equal"]] == [alignment[k] for k in ["S", "D", "I", "equal"]]


def build_comparator(basic, without_accents, english):
    def transform(text, policy):
        if policy == "raw_codepoints":
            intermediate = normalized = text
            units = list(text)
        elif policy == "raw_whitespace_words":
            intermediate = normalized = text
            units = text.split()
        elif policy == "whisper_english_words":
            intermediate = normalized = english(text)
            units = normalized.split()
        elif policy == "nfc_no_space_graphemes":
            intermediate = unicodedata.normalize("NFC", text)
            units = [x for x in regex.findall(r"\X", intermediate) if not x.isspace()]
            normalized = "".join(units)
        else:
            if policy == "nfc_no_space_codepoints":
                intermediate = unicodedata.normalize("NFC", text)
            elif policy == "whisper_basic_no_space_codepoints":
                intermediate = basic(text)
            elif policy == "whisper_basic_no_diacritics_codepoints":
                intermediate = without_accents(text)
            else:
                raise ValueError("Unknown explicit text policy: " + policy)
            normalized = "".join(x for x in intermediate if not x.isspace())
            units = list(normalized)
        return {"normalizer_output": intermediate, "normalized_text": normalized, "units": units}

    def compare(reference, hypothesis, policy="raw_codepoints"):
        r, h = transform(reference, policy), transform(hypothesis, policy)
        aligned = align_units(r["units"], h["units"])
        verify_script(r["units"], h["units"], aligned)
        return {"policy": policy, "reference": reference, "hypothesis": hypothesis,
                "reference_transformation": r, "hypothesis_transformation": h, "alignment": aligned}
    return compare


def run(output):
    if output.exists():
        raise FileExistsError("Preserve evidence; choose a new output directory")
    manifest_source = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for r in manifest_source["files"]:
        actual = identity(ROOT / r["local_path"])
        if actual["bytes"] != r["bytes"] or actual["sha256"] != r["sha256"]:
            raise ValueError("Changed adopted source: " + r["name"])
    if importlib.metadata.version("regex") != "2026.9.29":
        raise RuntimeError("Different grapheme-library condition")
    sys.path.insert(0, str(SOURCE))
    import whisper.normalizers as normalizers
    if Path(normalizers.__file__).resolve() != (SOURCE / "whisper/normalizers/__init__.py").resolve():
        raise RuntimeError("Imported a different normalizer source")
    compare = build_comparator(normalizers.BasicTextNormalizer(),
                               normalizers.BasicTextNormalizer(remove_diacritics=True),
                               normalizers.EnglishTextNormalizer())
    pairs = {
        "T01": ["看看这一页。", "看这一页"],
        "T02": ["I can't read twenty one pages.", "I can not read 21 pages."],
        "T03": ["John's book", "John is book"], "T04": ["[noise]", ""], "T05": ["", "你好"],
        "T06": ["Read Page 3.", "read page three"], "T07": ["café", "cafe"],
        "T08": ["é", "e\u0301"], "T09": ["👩‍💻", "👩"], "T10": ["看 书", "看书"],
        "T11": ["hello\nworld", "hello world"],
    }
    raw, nfc, basic = "raw_codepoints", "nfc_no_space_codepoints", "whisper_basic_no_space_codepoints"
    words, eng = "raw_whitespace_words", "whisper_english_words"
    policies = {"T01": [raw, basic, words], "T02": [words, eng], "T03": [words, eng],
                "T04": [raw, basic], "T05": [raw], "T06": [words, eng],
                "T07": [raw, basic, "whisper_basic_no_diacritics_codepoints"], "T08": [raw, nfc],
                "T09": [raw, "nfc_no_space_graphemes"], "T10": [raw, nfc, words], "T11": [raw, words]}
    items = [{"id": name, "reference": text, "duration_ms": duration} for name, text, duration in
             [("A", "看书", 2000), ("B", "看看这一页", 5000), ("C", "", 1000),
              ("D", "请打开书", 4000), ("E", "今天下雨", 8000)]]
    condition = "authored-baseline"
    def ok(name, number, text):
        return {"condition": condition, "id": name, "attempt": number, "status": "ok", "hypothesis": text}
    attempts = [ok("A", 1, "看书"), ok("B", 1, "看这一页"), ok("B", 2, "看看这一页"),
                ok("C", 1, "你好"), {"condition": condition, "id": "D", "attempt": 1,
                                     "status": "error", "error_code": "author_oom"}, ok("D", 2, "请打开书")]
    word_refs = [{"id": "w1", "word": "看", "start": 1., "end": 1.4},
                 {"id": "w2", "word": "书", "start": 2., "end": 2.5}]
    word_hyps = [{"id": "w1", "word": "看", "start": 1.1, "end": 1.3},
                 {"id": "w2", "word": "书", "start": 2.4, "end": 2.9}]
    output.mkdir(parents=True)
    write_json(output / "authored-inputs.json", {"origin": "all text, durations, attempts and times are author fixtures",
               "pairs": pairs, "policies": policies, "manifest": items, "attempts": attempts,
               "word_references": word_refs, "word_hypotheses": word_hyps})
    results = {name: {p: compare(*pair, p) for p in policies[name]} for name, pair in pairs.items()}
    checks = []
    def check(name, passed, observed):
        checks.append({"id": name, "passed": bool(passed), "observed": observed})
    def metric(name, policy):
        return results[name][policy]["alignment"]
    def close(a, b):
        return abs(a - b) < 1e-9
    examples = [compare("看书", h) for h in ["看报", "看", "看新书"]]
    counts = [[c["alignment"][k] for k in ["S", "D", "I"]] for c in examples]
    check("M01", counts == [[1, 0, 0], [0, 1, 0], [0, 0, 1]], {"counts": counts, "scripts_verified": True})
    empties = [compare("", ""), compare("", "你好"), compare("看书", "")]
    empty_score = corpus_score(empties[:2])
    check("M02", [x["alignment"]["rate"] for x in empties] == [None, None, 1]
          and empty_score["rate"] is None and empty_score["empty_reference_insertions"] == 2,
          {"empty_reference_corpus": empty_score})
    strings = [list(x) for n in range(4) for x in itertools.product("ab", repeat=n)]
    exhaustive = []
    for r, h in itertools.product(strings, repeat=2):
        a = align_units(r, h)
        expected, count_sets, paths = all_alignments_oracle(r, h)
        verify_script(r, h, a)
        exhaustive.append({"reference": r, "hypothesis": h, "distance": a["distance"],
                           "oracle_distance": expected, "oracle_optimal_count_sets": count_sets,
                           "enumerated_alignment_paths": paths})
    check("M03", len(exhaustive) == 225 and all(x["distance"] == x["oracle_distance"] for x in exhaustive),
          {"pair_count": len(exhaustive), "independent_full_path_enumeration": True})
    tie = align_units(list("ab"), list("ba"))
    tie_distance, tie_counts, _ = all_alignments_oracle(list("ab"), list("ba"))
    check("M04", tie_distance == tie["distance"] == 2 and [tie[k] for k in ["S", "D", "I"]] == [2, 0, 0]
          and tie_counts == [(0, 1, 1), (2, 0, 0)], {"chosen": tie, "all_optimal_counts": tie_counts})
    chinese = {name: {p: [metric(name, p)["N"], metric(name, p)["distance"]] for p in policies[name]}
               for name in ["T01", "T10"]}
    check("M05", chinese == {"T01": {raw: [6, 2], basic: [5, 1], words: [1, 1]},
                             "T10": {raw: [3, 1], nfc: [2, 0], words: [2, 2]}}, chinese)
    english = {name: [metric(name, words)["distance"], metric(name, eng)["distance"]] for name in ["T02", "T06"]}
    check("M06", english == {"T02": [4, 0], "T06": [3, 0]} and metric("T02", words)["N"] == 6, english)
    possessive = results["T03"][eng]
    check("M07", metric("T03", words)["distance"] == 2 and metric("T03", eng)["distance"] == 0
          and possessive["reference_transformation"]["normalized_text"] == "john is book",
          {"original_distance": 2, "normalized_reference": possessive["reference_transformation"],
           "normalized_hypothesis": possessive["hypothesis_transformation"], "semantic_equivalence_claimed": False})
    check("M08", metric("T04", raw)["N"] == 7 and metric("T04", basic)["N"] == 0
          and metric("T04", basic)["distance"] == 0 and metric("T04", basic)["rate"] is None, results["T04"])
    unicode_rows = {name: {p: [metric(name, p)["N"], metric(name, p)["distance"]] for p in policies[name]}
                    for name in ["T07", "T08", "T09", "T11"]}
    check("M09", unicode_rows == {"T07": {raw: [4, 1], basic: [4, 1], "whisper_basic_no_diacritics_codepoints": [4, 0]},
          "T08": {raw: [1, 2], nfc: [1, 0]}, "T09": {raw: [3, 2], "nfc_no_space_graphemes": [1, 1]},
          "T11": {raw: [11, 1], words: [2, 0]}}, unicode_rows)
    over = compare("看", "看书书书")
    check("M10", over["alignment"]["I"] == 3 and over["alignment"]["rate"] == 3, over)
    macro = corpus_score([compare("看", "书"), compare("一二三四五六七八九", "一二三四五六七八九")])
    check("M11", close(macro["rate"], .1) and close(macro["macro_nonempty_reference_rate"], .5), macro)
    def evaluate(records=attempts, source_items=items, policy="first_success", missing_penalty=True):
        return evaluate_manifest(source_items, records, condition, compare, policy, missing_penalty)
    first = evaluate()
    coverage, subset = first["coverage"], first["scored_subset"]
    check("M12", coverage == {"scored_items": 4, "manifest_items": 5, "item_fraction": .8,
          "scored_duration_ms": 12000, "manifest_duration_ms": 20000, "duration_fraction": .6,
          "scored_reference_units": 11, "manifest_reference_units": 15, "reference_unit_fraction": 11/15}
          and subset["distance"] == 3 and close(subset["rate"], 3/11)
          and close(subset["macro_nonempty_reference_rate"], 1/15)
          and subset["empty_reference_insertions"] == 2 and first["full_manifest_score"] is None,
          {"coverage": coverage, "scored_subset": subset, "full_manifest_score": first["full_manifest_score"]})
    reverse, last = evaluate(attempts[::-1]), evaluate(policy="last_success")
    selection = lambda value: [[row["id"], row["selected_attempt"]] for row in value["rows"]]
    check("M13", selection(first) == selection(reverse) == [["A", 1], ["B", 1], ["C", 1], ["D", 2], ["E", None]]
          and selection(last)[1] == ["B", 2] and close(last["scored_subset"]["rate"], 2/11)
          and len(first["all_attempts"]) == 6, {"first_selection": selection(first), "last_selection": selection(last),
                                              "last_success_subset": last["scored_subset"]})
    failed = evaluate(attempts + [{"condition": condition, "id": "E", "attempt": 1,
                                  "status": "error", "error_code": "author_timeout"}])
    returned_empty = evaluate(attempts + [ok("E", 1, "")])
    check("M14", first["rows"][-1]["state"] == "missing" and failed["rows"][-1]["state"] == "failed"
          and returned_empty["rows"][-1]["state"] == "scored" and failed["full_manifest_score"] is None
          and returned_empty["complete_manifest"] and close(returned_empty["full_manifest_score"]["rate"], 7/15)
          and first["explicit_missing_as_empty_policy"]["assumed_empty_ids"] == ["E"]
          and close(first["explicit_missing_as_empty_policy"]["score"]["rate"], 7/15),
          {"three_states": [first["rows"][-1]["state"], failed["rows"][-1]["state"], returned_empty["rows"][-1]["state"]],
           "actual_empty_full_score": returned_empty["full_manifest_score"],
           "explicit_hypothetical_policy": first["explicit_missing_as_empty_policy"]})
    rejected = []
    def reject(label, action):
        try:
            action()
        except ValueError as error:
            rejected.append({"case": label, "error": str(error)})
        else:
            raise AssertionError("Expected rejection: " + label)
    reject("str instead of unit list", lambda: align_units("a", ["a"]))
    reject("empty unit", lambda: align_units([""], []))
    reject("bool grid budget", lambda: align_units([], [], True))
    reject("zero grid budget", lambda: align_units([], [], 0))
    reject("grid budget exceeded", lambda: align_units(["a"], ["a"], 1))
    reject("duplicate manifest ID", lambda: evaluate(source_items=items + [items[0]]))
    for value in [-1, True]:
        bad = copy.deepcopy(items); bad[0]["duration_ms"] = value
        reject("invalid duration " + str(value), lambda bad=bad: evaluate(source_items=bad))
    for label, replacement in [("unknown ID", {"id": "Z"}), ("mixed condition", {"condition": "different"}),
                               ("attempt zero", {"attempt": 0}), ("attempt bool", {"attempt": True}),
                               ("unknown status", {"status": "unknown"})]:
        bad = copy.deepcopy(attempts); bad[0].update(replacement)
        reject(label, lambda bad=bad: evaluate(bad))
    reject("duplicate attempt key", lambda: evaluate(attempts + [attempts[0]]))
    bad = copy.deepcopy(attempts); del bad[0]["hypothesis"]
    reject("ok without hypothesis", lambda: evaluate(bad))
    bad = copy.deepcopy(attempts); bad[4]["hypothesis"] = ""
    reject("error with hypothesis", lambda: evaluate(bad))
    bad = copy.deepcopy(attempts); del bad[4]["error_code"]
    reject("error without code", lambda: evaluate(bad))
    for label, intervals in [("negative time", [[-1, 1]]), ("nonfinite time", [[0, float("nan")]]),
                              ("reverse interval", [[2, 1]])]:
        reject(label, lambda intervals=intervals: summarize_intervals(intervals))
    reject("unknown pre-matched word ID", lambda: boundary_errors(word_refs, [{"id": "new", "word": "看", "start": 1, "end": 2}]))
    check("M15", len(rejected) == 21, {"rejected_count": len(rejected), "cases": rejected})
    boundary = boundary_errors(word_refs, word_hyps)
    zero = [{"id": "z", "word": "", "start": 0., "end": 0.}]
    zero_boundary = boundary_errors(zero, zero)
    partial_boundary = boundary_errors(word_refs, word_hyps[:1])
    check("M16", close(boundary["mean_absolute_error_seconds"], .25)
          and close(boundary["max_absolute_error_seconds"], .4) and boundary["boundaries_within_tolerance"] == 2
          and all(r["text_equal"] for r in boundary["rows"]) and close(boundary["rows"][0]["iou"], .5)
          and close(boundary["rows"][1]["iou"], 1/9) and zero_boundary["rows"][0]["iou"] is None
          and partial_boundary["coverage"] == .5, {"complete": boundary, "zero_duration": zero_boundary,
                                                   "partial": partial_boundary})
    intervals = {"overlap": summarize_intervals([[0, 30], [10, 40]]),
                 "retry": summarize_intervals([[0, 30], [0, 30]]),
                 "selected": summarize_intervals([[5, 12], [40, 45], [20, 20]])}
    check("M17", intervals["overlap"]["sum_duration"] == 60 and intervals["overlap"]["union_duration"] == 40
          and intervals["overlap"]["repeated_duration"] == 20 and intervals["retry"]["union_duration"] == 30
          and intervals["selected"]["union_duration"] == 12, intervals)
    write_json(output / "pair-comparisons.json", {"pairs": results, "basic_edit_examples": examples,
               "empty_examples": empties, "over100percent_example": over})
    write_json(output / "exhaustive-oracle.json", exhaustive)
    write_json(output / "corpus-reports.json", {"first_success": first, "reversed_records": reverse,
               "last_success": last, "explicit_failure_E": failed, "actual_empty_E": returned_empty})
    write_json(output / "time-and-coverage.json", {"boundaries": boundary, "zero_duration": zero_boundary,
               "partial_boundaries": partial_boundary, "intervals": intervals})
    report = {"kind": "author_transcript_metric_and_coverage_checks_not_ASR",
              "environment": {"python": platform.python_version(), "unicode_database": unicodedata.unidata_version,
                              "regex": importlib.metadata.version("regex"), "neural_inference": False},
              "source_manifest": identity(MANIFEST),
              "implementation": [identity(HERE / n) for n in
                                 ["TRANSCRIPT_METRICS_SPEC_V1.md", "asr_metrics.py", "transcript_metrics_probe.py"]],
              "checks": checks, "passed": sum(x["passed"] for x in checks), "total": len(checks),
              "text_pairs": len(pairs), "policy_comparisons": sum(len(x) for x in policies.values()),
              "artifacts": [identity(p) for p in sorted(output.iterdir())],
              "not_run": ["ASR", "audio/duration measurement", "neural inference", "training", "GPU",
                          "automatic word alignment", "speaker attribution", "performance benchmark"]}
    write_json(output / "report.json", report)
    print(json.dumps({k: report[k] for k in ["passed", "total", "text_pairs", "policy_comparisons"]}))
    if report["passed"] != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/transcript-metrics-v1")
    run(parser.parse_args().output.resolve())
