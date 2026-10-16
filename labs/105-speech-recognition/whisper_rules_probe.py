"""Original fixtures against unmodified Whisper rule functions, without a model."""
import argparse
import hashlib
import importlib.metadata
import json
import math
import platform
from pathlib import Path
import sys
from types import SimpleNamespace
import warnings

import numpy as np
import torch
import numba

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MANIFEST = ROOT / "research/manifests/multimodal-asr-whisper-code-v1.json"
SOURCE_ROOT = ROOT / ".references/multimodal-audio/whisper/code"


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def normalize(value):
    if isinstance(value, np.ndarray):
        return normalize(value.tolist())
    if isinstance(value, np.generic):
        return normalize(value.item())
    if isinstance(value, torch.Tensor):
        return normalize(value.detach().cpu().numpy())
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    if isinstance(value, dict):
        return {str(k): normalize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalize(v) for v in value]
    return value


def oracle_dtw(matrix):
    """Independent shortest-path implementation with a defined min/tie order."""
    rows, cols = matrix.shape
    costs = {}
    traces = {}
    for i in range(rows):
        for j in range(cols):
            if i == j == 0:
                costs[i, j] = float(matrix[i, j])
                traces[i, j] = None
                continue
            previous = [(i - 1, j - 1), (i - 1, j), (i, j - 1)]
            previous = [p for p in previous if p in costs]
            chosen = min(previous, key=costs.get)
            costs[i, j] = costs[chosen] + float(matrix[i, j])
            traces[i, j] = chosen
    path, current = [], (rows - 1, cols - 1)
    while current is not None:
        path.append(current)
        current = traces[current]
    return costs[rows - 1, cols - 1], path[::-1]


def run(output):
    if output.exists():
        raise FileExistsError("Preserve prior evidence; choose a new output path")
    source_manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for r in source_manifest["files"]:
        p = ROOT / r["local_path"]
        b = p.read_bytes()
        if len(b) != r["bytes"] or hashlib.sha256(b).hexdigest() != r["sha256"]:
            raise ValueError("Upstream file changed: " + r["name"])
    versions = {name: importlib.metadata.version(name) for name in
                ["numpy", "torch", "tiktoken", "numba", "llvmlite", "more-itertools", "regex"]}
    expected_versions = {
        "numpy": "2.3.5", "torch": "2.9.1+cpu", "tiktoken": "0.12.0",
        "numba": "0.62.1", "llvmlite": "0.45.1",
        "more-itertools": "10.8.0", "regex": "2026.9.29",
    }
    if versions != expected_versions:
        raise RuntimeError("Environment differs from the frozen B1 specification")
    torch.set_num_threads(1)
    numba.set_num_threads(1)
    sys.path.insert(0, str(SOURCE_ROOT))
    import whisper
    from whisper.tokenizer import get_tokenizer
    from whisper.decoding import (
        SuppressBlank, ApplyTimestampRules, GreedyDecoder,
        MaximumLikelihoodRanker, DecodingTask, DecodingOptions,
    )
    from whisper.timing import dtw, median_filter, WordTiming, merge_punctuations
    from whisper.normalizers import BasicTextNormalizer, EnglishTextNormalizer

    if Path(whisper.__file__).resolve() != (SOURCE_ROOT / "whisper/__init__.py").resolve():
        raise RuntimeError("Imported a different Whisper copy")
    output.mkdir(parents=True)
    checks = []

    def check(case, ok, observed, kind="functional"):
        checks.append({"id": case, "kind": kind, "expectation_met": bool(ok),
                       "observed": normalize(observed)})

    tk = get_tokenizer(True, num_languages=99, language="zh", task="transcribe")
    translated = get_tokenizer(True, num_languages=99, language="zh", task="translate")
    english = get_tokenizer(False)
    cantonese = get_tokenizer(True, num_languages=100, language="yue")
    names = ["eot", "sot", "language_token", "transcribe", "translate",
             "no_speech", "no_timestamps", "timestamp_begin"]
    got = {name: getattr(tk, name) for name in names}
    want = dict(zip(names, [50257, 50258, 50260, 50359, 50358, 50362, 50363, 50364]))
    check("W01", got == want and tk.encoding.n_vocab == 51865
          and tk.sot_sequence == (50258, 50260, 50359)
          and translated.sot_sequence == (50258, 50260, 50358)
          and english.sot_sequence == (50257,)
          and cantonese.timestamp_begin == 50365,
          {"zh_specials": got, "n_vocab": tk.encoding.n_vocab, "zh": tk.sot_sequence,
           "zh_translate": translated.sot_sequence, "english_only": english.sot_sequence,
           "cantonese100": cantonese.sot_sequence, "cantonese_timestamp_begin": cantonese.timestamp_begin})
    roundtrips = []
    for text in ["看看这一页。", " Read page 3.", " café Å", "原样\ufffd字符"]:
        tokens = tk.encode(text)
        words, groups = tk.split_tokens_on_unicode(tokens)
        roundtrips.append({"text": text, "tokens": tokens, "decoded": tk.decode(tokens),
                           "unicode_groups": words, "token_groups": groups,
                           "ok": tk.decode(tokens) == text and "".join(words) == text
                           and sum(groups, []) == tokens})
    rejected = False
    try:
        get_tokenizer(True, num_languages=99, language="yue")
    except ValueError:
        rejected = True
    check("W02", all(x["ok"] for x in roundtrips) and rejected,
          {"roundtrips": roundtrips, "yue99_rejected": rejected})
    text_tokens = tk.encode("看书")
    timed = [tk.timestamp_begin + 54] + text_tokens + [tk.timestamp_begin + 100]
    normal = tk.decode(timed)
    annotated = tk.decode_with_timestamps(timed)
    check("W03", normal == "看书" and annotated == "<|1.08|>看书<|2.00|>"
          and tk.encoding.encode_single_token("<|30.00|>") - tk.timestamp_begin == 1500,
          {"tokens": timed, "decode": normal, "decode_with_timestamps": annotated,
           "timestamp_entries": 1501})
    prefix = torch.tensor([tk.sot_sequence], dtype=torch.long)
    sample_begin = prefix.shape[1]
    vocab = tk.encoding.n_vocab

    def mask_ids(logits):
        return torch.where(torch.isneginf(logits[0]))[0].tolist()

    logits = torch.zeros((1, vocab))
    SuppressBlank(tk, sample_begin).apply(logits, prefix)
    later = torch.zeros_like(logits)
    SuppressBlank(tk, sample_begin).apply(later, torch.cat([prefix, torch.tensor([[10]])], dim=1))
    check("W04", set(mask_ids(logits)) == set(tk.encode(" ") + [tk.eot])
          and not torch.isneginf(later).any(),
          {"first_step_masked": mask_ids(logits), "later_masked_count": len(mask_ids(later)),
           "CTC_blank": False})
    first_allowed = {}
    for cap in [50, 0]:
        logits = torch.zeros((1, vocab))
        ApplyTimestampRules(tk, sample_begin, cap).apply(logits, prefix)
        first_allowed[cap] = torch.where(torch.isfinite(logits[0]))[0].tolist()
    check("W05", first_allowed[50] == list(range(tk.timestamp_begin, tk.timestamp_begin + 51))
          and first_allowed[0] == [tk.timestamp_begin], first_allowed)

    def rules_for(sequence, boosted):
        logits = torch.full((1, vocab), -20.)
        logits[0, boosted] = 10.
        tokens = torch.tensor([list(tk.sot_sequence) + sequence], dtype=torch.long)
        ApplyTimestampRules(tk, sample_begin, 50).apply(logits, tokens)
        return logits

    a, b = tk.encode("a")[0], tk.encode("b")[0]
    start = rules_for([tk.timestamp_begin], a)
    after_text = rules_for([tk.timestamp_begin, a], a)
    after_end = rules_for([tk.timestamp_begin, a, tk.timestamp_begin + 10], tk.eot)
    next_start = rules_for([tk.timestamp_begin, a, tk.timestamp_begin + 10,
                            tk.timestamp_begin + 10], a)
    grammar = {
        "after_start_timestamps_all_masked": bool(torch.isneginf(start[0, tk.timestamp_begin:]).all()),
        "after_start_text_allowed": bool(torch.isfinite(start[0, a])),
        "after_text_old_start_masked": bool(torch.isneginf(after_text[0, tk.timestamp_begin])),
        "after_text_next_tick_allowed": bool(torch.isfinite(after_text[0, tk.timestamp_begin + 1])),
        "after_end_same_tick_allowed": bool(torch.isfinite(after_end[0, tk.timestamp_begin + 10])),
        "after_end_previous_tick_masked": bool(torch.isneginf(after_end[0, tk.timestamp_begin + 9])),
        "after_end_text_masked": bool(torch.isneginf(after_end[0, :tk.eot]).all()),
        "after_end_eot_allowed": bool(torch.isfinite(after_end[0, tk.eot])),
        "after_next_start_timestamps_masked": bool(torch.isneginf(next_start[0, tk.timestamp_begin:]).all()),
    }
    check("W06", all(grammar.values()), grammar)
    logits = torch.full((1, vocab), -math.inf)
    values = {a: .30, b: .28, tk.timestamp_begin + 1: .22, tk.timestamp_begin + 2: .20}
    for k, p in values.items():
        logits[0, k] = math.log(p)
    seq = torch.tensor([list(tk.sot_sequence) + [tk.timestamp_begin, a]])
    ApplyTimestampRules(tk, sample_begin, 50).apply(logits, seq)
    allowed = torch.where(torch.isfinite(logits[0]))[0].tolist()
    check("W07", allowed == [tk.timestamp_begin + 1, tk.timestamp_begin + 2],
          {"author_probabilities": values, "allowed_after_rule": allowed,
           "timestamp_total": .42, "text_total": .58, "max_text": .30})
    greedy = GreedyDecoder(0, eot=4)
    tokens = torch.tensor([[0], [4]])
    logits = torch.tensor([[1., 4., 2., 0., -3.], [1., 4., 2., 0., -3.]])
    scores = torch.zeros(2)
    selected, complete = greedy.update(tokens, logits, scores)
    expected_score = 4 - math.log(sum(math.exp(v) for v in [1, 4, 2, 0, -3]))
    before = scores.clone()
    finalized, finalized_scores = greedy.finalize(selected, scores)
    torch.manual_seed(20261016)
    sampling = GreedyDecoder(2, eot=4)
    sample_logits = torch.tensor([[-math.inf, math.log(.25), math.log(.75), -math.inf, -math.inf]])
    sampled_score = torch.zeros(1)
    sampled, _ = sampling.update(torch.tensor([[0]]), sample_logits, sampled_score)
    sampled_id = int(sampled[0, -1])
    p = .25 if sampled_id == 1 else .75
    tempered_p = math.sqrt(p) / (math.sqrt(.25) + math.sqrt(.75))
    check("W08", selected.tolist() == [[0, 1], [4, 4]] and not bool(complete)
          and abs(float(scores[0]) - expected_score) < 1e-6 and float(scores[1]) == 0
          and torch.equal(scores, before) and finalized[:, -1].tolist() == [4, 4]
          and abs(float(sampled_score[0]) - math.log(p)) < 1e-6
          and abs(float(sampled_score[0]) - math.log(tempered_p)) > .01,
          {"greedy_tokens": selected, "greedy_scores": scores, "finalized_tokens": finalized,
           "finalized_scores": finalized_scores, "sample_temperature": 2, "sample_id": sampled_id,
           "recorded_score": sampled_score, "untempered_logp": math.log(p),
           "tempered_logp": math.log(tempered_p)})
    candidates = [[torch.tensor([a]), torch.tensor([a, b, a, b])]]
    ranked = {str(alpha): MaximumLikelihoodRanker(alpha).rank(candidates, [[-1., -2.]])
              for alpha in [None, 0, 1]}
    check("W09", ranked == {"None": [1], "0": [0], "1": [0]},
          {"lengths": [1, 4], "sum_logprob": [-1, -2], "selected": ranked})
    dtw_reports = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for matrix in [np.array([[0, 9, 9], [9, 0, 9], [9, 9, 0]], dtype=float),
                       np.array([[0, 0], [1, 0]], dtype=float)]:
            native = dtw(torch.tensor(matrix, dtype=torch.float64))
            native_path = list(zip(native[0].tolist(), native[1].tolist()))
            native_cost = sum(float(matrix[i, j]) for i, j in native_path)
            best_cost, best_path = oracle_dtw(matrix)
            dtw_reports.append({"matrix": matrix, "native_path": native_path,
                                "native_cost": native_cost, "oracle_path": best_path,
                                "oracle_cost": best_cost})
    check("W10", dtw_reports[0]["native_cost"] == dtw_reports[0]["oracle_cost"] == 0,
          dtw_reports[0])
    diagnosis = dtw_reports[1]
    diagnosis["conformance"] = diagnosis["native_cost"] == diagnosis["oracle_cost"]
    check("W11", diagnosis["native_path"] == [(0, 0), (1, 0), (1, 1)]
          and diagnosis["native_cost"] == 1 and diagnosis["oracle_cost"] == 0,
          diagnosis, kind="defect_diagnostic")
    median = median_filter(torch.tensor([0., 9., 0., 9., 0.]), 3)
    short = median_filter(torch.tensor([2.]), 7)
    check("W12", median.tolist() == [9, 0, 9, 0, 9] and short.tolist() == [2],
          {"median": median, "short_input": short})
    basic = BasicTextNormalizer()
    no_accents = BasicTextNormalizer(remove_diacritics=True)
    split = BasicTextNormalizer(split_letters=True)
    english_normalizer = EnglishTextNormalizer()
    normalize_cases = [
        (basic, "[noise] CAFÉ, 看看!", " café 看看 "),
        (no_accents, "[noise] CAFÉ, 看看!", " cafe 看看 "),
        (split, "看看！", "看 看 "),
        (english_normalizer, "I can't read twenty one pages.", "i can not read 21 pages"),
        (english_normalizer, "I can not read 21 pages.", "i can not read 21 pages"),
        (english_normalizer, "Colour, centre, theatre.", "color center theater"),
        (english_normalizer, "one hundred and five dollars", "$105"),
        (english_normalizer, "John's book", "john is book"),
    ]
    normalized = [{"source": text, "expected": expected, "actual": normalizer(text)}
                  for normalizer, text, expected in normalize_cases]
    check("W13", all(r["actual"] == r["expected"] for r in normalized), normalized)
    alignment = [WordTiming(" (", [10], 0, .1, .8), WordTiming("read", [11], .1, .4, .9),
                 WordTiming(".", [12], .4, .5, .7)]
    merge_punctuations(alignment, "(", ".")
    punctuation = [vars(x).copy() for x in alignment]
    middle = punctuation[1]
    check("W14", middle == {"word": " (read.", "tokens": [10, 11, 12],
                           "start": .1, "end": .4, "probability": .9}
          and punctuation[0]["tokens"] == punctuation[2]["tokens"] == [],
          {"origin": "author_specified_WordTiming_not_ASR", "after_merge": punctuation})
    options = DecodingOptions(prefix=list(range(100, 107)), prompt=list(range(200, 212)))
    authored = SimpleNamespace(options=options, n_ctx=20, sample_len=6,
                               sot_sequence=tk.sot_sequence, tokenizer=tk)
    initial = DecodingTask._get_initial_tokens(authored)
    expected_initial = (tk.sot_prev, *range(203, 212), *tk.sot_sequence, *range(103, 107))
    check("W15", initial == expected_initial and len(initial) == 17,
          {"author_n_ctx": 20, "author_sample_len": 6, "initial_tokens": initial})
    authored.sample_len = 10
    zero_budget = DecodingTask._get_initial_tokens(authored)
    check("W16", zero_budget == (tk.sot_prev, *range(203, 212), *tk.sot_sequence, *range(100, 107))
          and len(zero_budget) == 20,
          {"computed_max_prefix_len": 0, "retained_prefix_count": 7,
           "initial_tokens": zero_budget, "context_budget_guarantee": False},
          kind="boundary_observation")
    (output / "authored-dtw-comparisons.json").write_text(
        json.dumps(normalize(dtw_reports), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "tokenizer-roundtrips.json").write_text(
        json.dumps(normalize(roundtrips), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {
        "kind": "fixed_Whisper_rules_on_author_inputs_no_model",
        "environment": {"python": platform.python_version(), "packages": versions,
                        "device": "cpu", "torch_threads": 1, "numba_threads": 1},
        "source_manifest": identity(MANIFEST),
        "implementation": [identity(HERE / n) for n in
                           ["WHISPER_RULES_SPEC_V1.md", "whisper_rules_probe.py"]],
        "imported_module": str(Path(whisper.__file__).resolve()),
        "checks": checks,
        "expectations_met": sum(c["expectation_met"] for c in checks),
        "total_expectations": len(checks),
        "functional_checks_passed": sum(c["expectation_met"] and c["kind"] == "functional" for c in checks),
        "diagnostics_confirmed": [c["id"] for c in checks if c["kind"] == "defect_diagnostic" and c["expectation_met"]],
        "boundary_observations": [c["id"] for c in checks if c["kind"] == "boundary_observation"],
        "warnings": [str(w.message) for w in caught],
        "artifacts": [identity(p) for p in sorted(output.iterdir())],
        "not_run": ["model loading", "neural encoder/decoder", "decode/transcribe full flow",
                    "find_alignment model attention", "ASR", "training", "GPU", "listening"],
    }
    (output / "report.json").write_text(json.dumps(normalize(report), ensure_ascii=False,
                                                   indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ["expectations_met", "total_expectations", "functional_checks_passed",
                       "diagnostics_confirmed", "boundary_observations"]}))
    if report["expectations_met"] != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/whisper-rules-v1")
    run(parser.parse_args().output.resolve())
