"""Run fixed local tokenizer cases only, never load or execute model weights."""
from collections import Counter
import contextlib
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "research/application-rerank-tokenizer-inputs.json"
OUT = ROOT / "research/results/application-rerank-tokenizer-v2.json"
assert not OUT.exists()
inputs = json.loads(INPUT.read_text(encoding="utf-8"))
BASE = ROOT / ".references/application-rerank-sources/bge-reranker-base"
for row in inputs["file_bindings"]:
    raw = (BASE / row["name"]).read_bytes()
    assert len(raw) == row["bytes"] and hashlib.sha256(raw).hexdigest() == row["sha256"]
for package, expected in inputs["runtime"].items():
    assert version(package) == expected
diagnostics = io.StringIO()
with contextlib.redirect_stderr(diagnostics), contextlib.redirect_stdout(diagnostics):
    tokenizer = AutoTokenizer.from_pretrained(str(BASE), use_fast=True, local_files_only=True, trust_remote_code=False)
assert tokenizer.is_fast
tokenizer.padding_side = inputs["settings"]["padding_side"]
tokenizer.truncation_side = inputs["settings"]["truncation_side"]
backend = json.loads(tokenizer.backend_tokenizer.to_str())


def bounded_config(value):
    if isinstance(value, dict):
        return {key: bounded_config(item) for key, item in value.items()}
    if isinstance(value, list):
        return [bounded_config(item) for item in value]
    if isinstance(value, str) and len(value) > 512:
        return {"text_chars": len(value), "utf8_sha256": hashlib.sha256(value.encode("utf-8")).hexdigest(), "body_omitted": True}
    return value


def encode(query, document, **kwargs):
    return tokenizer(query, text_pair=document, return_offsets_mapping=True, return_attention_mask=True,
                     return_special_tokens_mask=True, return_token_type_ids=True, **kwargs)


def describe(encoding, query, document, batch_index=0, batched=False):
    fields = {key: (value[batch_index] if batched else value) for key, value in encoding.items()}
    seq = encoding.sequence_ids(batch_index)
    token_strings = tokenizer.convert_ids_to_tokens(fields["input_ids"])
    token_rows = []
    for i, (tid, token, sid, offsets, special, attention) in enumerate(zip(fields["input_ids"], token_strings, seq,
            fields["offset_mapping"], fields["special_tokens_mask"], fields["attention_mask"], strict=True)):
        lo, hi = offsets
        original = query if sid == 0 else document if sid == 1 else None
        if original is not None:
            assert 0 <= lo <= hi <= len(original)
            surface = original[lo:hi]
        else:
            surface = None
        token_rows.append({"position": i, "id": tid, "token": token, "sequence_id": sid, "offset": [lo, hi],
                           "source_surface": surface, "special_tokens_mask": special, "attention_mask": attention,
                           "token_type_id": fields["token_type_ids"][i]})
    counts = Counter(str(sid) for sid, attention in zip(seq, fields["attention_mask"], strict=True) if attention)
    assert all(tid == 0 for tid in fields["token_type_ids"])
    return {"length": len(token_rows), "active_tokens_by_sequence": dict(counts),
            "padding_count": sum(mask == 0 for mask in fields["attention_mask"]), "tokens": token_rows}


cases = []
with contextlib.redirect_stderr(diagnostics), contextlib.redirect_stdout(diagnostics):
    for case in inputs["cases"]:
        q, d = case["query"], case["document"]
        before = describe(encode(q, d, truncation=False), q, d)
        row = {"input": case, "untruncated": before,
               "normalizer_output": {"query": tokenizer.backend_tokenizer.normalizer.normalize_str(q),
                                     "document": tokenizer.backend_tokenizer.normalizer.normalize_str(d)}}
        try:
            encoded = encode(q, d, truncation=case["truncation"], max_length=case["max_length"], padding=False)
            after = describe(encoded, q, d)
            row.update(status="encoded", truncated=after,
                       removed_tokens_by_sequence={key: before["active_tokens_by_sequence"].get(key, 0) - after["active_tokens_by_sequence"].get(key, 0)
                                                   for key in ["0", "1"]})
            assert after["length"] <= case["max_length"]
        except Exception as exc:
            row.update(status="tokenizer_error", error_type=type(exc).__name__, error=str(exc))
        cases.append(row)
    by_id = {c["id"]: c for c in inputs["cases"]}
    selected = [by_id[cid] for cid in inputs["batch_case_ids"]]
    batch = encode([c["query"] for c in selected], [c["document"] for c in selected],
                   padding=True, truncation="only_second", max_length=512)
    batched = [{"case_id": c["id"], **describe(batch, c["query"], c["document"], index, True)}
               for index, c in enumerate(selected)]
    for row in batched:
        single = next(c["truncated"] for c in cases if c["input"]["id"] == row["case_id"])
        active_ids = [t["id"] for t in row["tokens"] if t["attention_mask"]]
        row["single_active_ids"] = [t["id"] for t in single["tokens"]]
        row["batch_active_ids"] = active_ids
        row["active_ids_equal_single"] = active_ids == row["single_active_ids"]
        first_pad = next((i for i, t in enumerate(row["tokens"]) if not t["attention_mask"]), len(row["tokens"]))
        assert all(not t["attention_mask"] for t in row["tokens"][first_pad:])

result = {
    "date": datetime.now(timezone.utc).isoformat(), "scope": "Fixed local fast-tokenizer execution, no model loading or inference.",
    "input_identity": {"path": INPUT.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest()},
    "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "python": sys.version, "versions": {name: version(name) for name in inputs["runtime"]},
    "tokenizer_class": type(tokenizer).__name__, "vocab_size": tokenizer.vocab_size, "len_tokenizer": len(tokenizer),
    "special_tokens": tokenizer.special_tokens_map, "model_input_names": tokenizer.model_input_names,
    "backend": {key: bounded_config(backend.get(key)) for key in ["normalizer", "pre_tokenizer", "post_processor", "decoder"]},
    "model_vocabulary_summary": {"type": backend["model"]["type"], "entries": len(backend["model"]["vocab"]), "full_vocabulary_read": False},
    "cases": cases, "padded_batch": batched, "captured_diagnostics": diagnostics.getvalue(),
    "batch_equivalence": "passed" if all(r["active_ids_equal_single"] for r in batched) else "difference_observed_needs_explanation",
}
with OUT.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"class": result["tokenizer_class"], "cases": [
    {"id": r["input"]["id"], "before": r["untruncated"]["length"], "status": r["status"],
     "after": r.get("truncated", {}).get("length"), "removed": r.get("removed_tokens_by_sequence"), "error": r.get("error")}
    for r in cases], "batch_padding": [r["padding_count"] for r in batched],
    "batch_equivalence": [{"case_id": r["case_id"], "equal": r["active_ids_equal_single"],
                           "single": r["single_active_ids"], "batch": r["batch_active_ids"]} for r in batched],
    "diagnostics": result["captured_diagnostics"]}, ensure_ascii=False, indent=2))
