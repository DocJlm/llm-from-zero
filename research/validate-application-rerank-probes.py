"""Check saved bounded probe evidence without re-running tokenizer or model."""
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


for name in ["application-rerank-hand-inputs.json", "application-rerank-tokenizer-inputs.json"]:
    raw = subprocess.check_output(["git", "show", "77130b1:research/" + name], cwd=ROOT)
    assert raw == (ROOT / "research" / name).read_bytes()
hand = read("research/results/application-rerank-hand-v1.json")
assert hand["input_sha256"] == identity("research/application-rerank-hand-inputs.json")["sha256"]
assert hand["script_sha256"] == identity("research/application-rerank-hand-probe.py")["sha256"]
expected = {0: [("T01", "4/3"), ("T05", "1"), ("T03", "5/6"), ("T02", "1/2")],
            60: [("T01", "124/3843"), ("T03", "125/3906"), ("T05", "1/61"), ("T02", "1/62")]}
for row in hand["rrf"]:
    assert [(r["doc_id"], r["fraction"]) for r in row["ranking"]] == expected[row["constant"]]
    for scored in row["ranking"]:
        assert sum((Fraction(p["fraction"]) for p in scored["contributions"]), Fraction()) == Fraction(scored["fraction"])
assert [r["ranking"] for r in hand["score_unit_scaling"]] == [["A", "B"], ["B", "A"]]
assert hand["candidate_ceiling"]["fraction"] == "1/2" and hand["candidate_ceiling"]["enumerated_rankings"] == 6
assert hand["simple_sign_tail"] == {"fraction": "1/16", "decimal": 0.0625, "not_author_reproduction": True}
for row in hand["bce"][:3]:
    p, y = row["sigmoid"], row["label"]
    direct = -(math.log(p) if y else math.log1p(-p))
    assert math.isclose(direct, row["stable_loss"], rel_tol=1e-14)
assert hand["bce"][3]["stable_loss"] == 1000 and hand["bce"][3]["gradient"] == 1

inputs = read("research/application-rerank-tokenizer-inputs.json")
token = read("research/results/application-rerank-tokenizer-v2.json")
assert token["input_identity"]["sha256"] == identity("research/application-rerank-tokenizer-inputs.json")["sha256"]
assert token["script_sha256"] == identity("research/application-rerank-tokenizer-probe.py")["sha256"]
by_id = {r["input"]["id"]: r for r in token["cases"]}
assert [r["input"] for r in token["cases"]] == inputs["cases"]
assert token["tokenizer_class"] == "XLMRobertaTokenizerFast" and token["vocab_size"] == token["len_tokenizer"] == 250002
errors = {key: row["error"] for key, row in by_id.items() if row["status"] == "tokenizer_error"}
assert set(errors) == {"long_query_only_second", "tiny_budget"}
assert all(text.startswith("Truncation error:") for text in errors.values())
assert by_id["long_document"]["untruncated"]["length"] == 532
assert by_id["long_document"]["truncated"]["length"] == 512
assert by_id["long_document"]["removed_tokens_by_sequence"] == {"0": 0, "1": 20}
assert by_id["long_both_longest"]["removed_tokens_by_sequence"] == {"0": 268, "1": 268}
assert by_id["long_both_longest"]["truncated"]["active_tokens_by_sequence"] == {"None": 4, "0": 254, "1": 254}
assert by_id["whitespace"]["truncated"]["length"] == 6 and by_id["nul"]["truncated"]["length"] == 8
checked = 0
for row in token["cases"]:
    for key in ["untruncated", "truncated"]:
        if key not in row:
            continue
        encoded = row[key]
        assert len(encoded["tokens"]) == encoded["length"]
        for i, t in enumerate(encoded["tokens"]):
            assert t["position"] == i and t["token_type_id"] == 0 and t["attention_mask"] == 1
            sid = t["sequence_id"]
            if sid is not None:
                text = row["input"]["query" if sid == 0 else "document"]
                lo, hi = t["offset"]
                assert 0 <= lo <= hi <= len(text)
                assert t["source_surface"] == text[lo:hi]
            checked += 1
batch = {r["case_id"]: r for r in token["padded_batch"]}
assert {key for key, row in batch.items() if not row["active_ids_equal_single"]} == {"empty_document"}
assert batch["empty_document"]["single_active_ids"] == [0, 6, 14371, 4465, 4723, 354, 22517, 32, 2]
assert batch["empty_document"]["batch_active_ids"] == [0, 6, 14371, 4465, 4723, 354, 22517, 32, 2, 2, 2]
for row in batch.values():
    assert row["padding_count"] == sum(t["attention_mask"] == 0 for t in row["tokens"])
    assert all(t["id"] == 1 and t["sequence_id"] is None for t in row["tokens"] if not t["attention_mask"])
literal = [t for t in by_id["literal_pad"]["truncated"]["tokens"] if t["id"] == 1]
assert len(literal) == 2 and all(t["attention_mask"] == 1 and t["special_tokens_mask"] == 0 for t in literal)
unicode_rows = by_id["unicode"]["truncated"]["tokens"]
accent = next(t for t in unicode_rows if t["sequence_id"] == 0 and t["offset"] == [7, 9])
assert accent["token"] == "▁é" and accent["source_surface"] == " e"

fast = ROOT / ".venv-dense/Lib/site-packages/transformers/tokenization_utils_fast.py"
snapshot = ROOT / ".references/application-rerank-sources/transformers-4.57.3/tokenization_utils_fast.py"
with snapshot.open("xb") as stream:
    stream.write(fast.read_bytes())
assert "batched_input = [(text, text_pair)] if text_pair else [text]" in fast.read_text(encoding="utf-8")
source = (ROOT / ".references/application-rerank-sources/transformers-4.57.3/modeling_xlm_roberta.py").read_text(encoding="utf-8")
assert "mask = input_ids.ne(padding_idx).int()" in source
result = {
    "date": "2026-10-06", "status": "bounded_saved_probes_checked_batch_difference_explained",
    "input_commit": "77130b1", "inputs_unchanged_since_commit": True, "case_count": 13,
    "encoded_cases": 11, "recorded_truncation_errors": errors, "token_annotations_checked": checked,
    "tokenizer_rerun_by_validator": False, "model_loading_or_forward": False,
    "batch_difference": {"case": "empty_document", "single_active_length": 9, "batch_active_length": 11,
                         "cause": "Transformers4.57.3 _encode_plus uses truthiness of text_pair; empty string takes single-sequence path.",
                         "not_relaxed_to_pass": "Original failed assertion/source preserved; new diagnostic records the difference."},
    "new_source_reading": [
        {**identity(snapshot.relative_to(ROOT).as_posix()), "scope": "603-665 only, _encode_plus complete; next method opening only", "evidence": "556d83"},
        {"path": ".references/application-rerank-sources/transformers-4.57.3/modeling_xlm_roberta.py",
         "scope": "77-140 and1537-1561; adopted embedding position path/function, adjacent export list only", "evidence": "556d83"},
    ],
    "original_surface_limit": "Native offsets are bounded raw slices, not guaranteed complete normalization alignment: combining-accent example excludes the accent in [7,9).",
    "literal_pad_limit": "Native tokenizer attention1 for literal pad, while model position helper tests id==pad; model forward not executed.",
    "artifacts": [identity(p) for p in [
        "research/application-rerank-hand-inputs.json", "research/application-rerank-tokenizer-inputs.json",
        "research/application-rerank-hand-probe.py", "research/application-rerank-tokenizer-probe.py",
        "research/results/application-rerank-hand-v1.json", "research/results/application-rerank-tokenizer-v2.json",
        "research/results/application-rerank-tokenizer-v1-source.py", "research/results/application-rerank-tokenizer-v1-failure.json",
    ]],
}
with (ROOT / "research/application-rerank-probe-validation.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(json.dumps({key: result[key] for key in ["status", "case_count", "encoded_cases", "token_annotations_checked", "model_loading_or_forward"]}, ensure_ascii=False))
