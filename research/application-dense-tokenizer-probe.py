"""Observe the fixed tokenizer on previously committed inputs; no model weights or forward."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-dense-sources/bge-small-zh-v1.5"
INPUT = ROOT / "research/inputs/application-dense-tokenizer-probe-v1.json"
OUTPUT = ROOT / "research/results/application-dense-tokenizer-v2.json"
FROZEN_SHA = "aac50f2a17654885fa208be0b3fde2a3b5c7a2d3b85f82364d16b1728e6af4b1"


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    from transformers import AutoTokenizer

    raw = INPUT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FROZEN_SHA, "Frozen input changed"
    config = json.loads(raw)
    runtime = json.loads((ROOT / "research/application-dense-runtime-resolution.json").read_text())
    versions = {row["name"]: version(row["name"]) for row in runtime["packages"]}
    assert all(versions[row["name"]] == row["version"] for row in runtime["packages"])
    source_manifest = json.loads((ROOT / ".references/application-dense-sources/acquisition-v1.json").read_text())
    prep = json.loads((ROOT / ".references/application-dense-runtime/preparation-v1.json").read_text())
    expected = {row["path"]: row for row in source_manifest["sources"] if "path" in row}
    expected.update({row["path"]: row for row in prep["tokenizer_files"]})
    source_files = []
    for name in ["config.json", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json", "vocab.txt"]:
        actual = identity(BASE / name)
        reference = expected[actual["path"]]
        assert actual["bytes"] == reference["bytes"] and actual["sha256"] == reference["sha256"]
        source_files.append(actual)
    tokenizer = AutoTokenizer.from_pretrained(str(BASE.resolve()), local_files_only=True, trust_remote_code=False,
                                             use_fast=True, do_lower_case=config["do_lower_case"])
    assert type(tokenizer).__name__ == config["tokenizer_class_required"] and tokenizer.is_fast
    tokenizer.padding_side = config["padding_side"]
    tokenizer.truncation_side = config["truncation_side"]
    base_kwargs = dict(add_special_tokens=True, return_offsets_mapping=True, return_attention_mask=True,
                       return_special_tokens_mask=True, return_token_type_ids=True, verbose=False)
    texts = list(config["texts"])
    texts.extend({"id": row["id"], "role": row["role"], "text": row["repeat"] * row["count"] + row["suffix"]}
                 for row in config["generated_texts"])
    observed = []
    for row in texts:
        prefix = config["query_prefix"] if row["role"] == "query" else ""
        text = prefix + row["text"]
        full = dict(tokenizer(text, truncation=False, padding=False, **base_kwargs))
        kept = dict(tokenizer(text, truncation=True, max_length=config["max_length"], padding=False, **base_kwargs))
        full_content = [(i, tuple(offset)) for i, offset, special in zip(
            full["input_ids"], full["offset_mapping"], full["special_tokens_mask"]) if not special]
        kept_content = [(i, tuple(offset)) for i, offset, special in zip(
            kept["input_ids"], kept["offset_mapping"], kept["special_tokens_mask"]) if not special]
        assert kept_content == full_content[:len(kept_content)], "Right truncation changed retained content"
        assert kept["input_ids"][0] == tokenizer.cls_token_id
        assert kept["input_ids"][-1] == tokenizer.sep_token_id
        assert len(kept["input_ids"]) <= config["max_length"]
        assert all(x == 1 for x in kept["attention_mask"]), "Unpadded single input"
        token_rows = []
        token_strings = tokenizer.convert_ids_to_tokens(kept["input_ids"])
        for position, (token_id, token, offset, special, type_id) in enumerate(zip(
                kept["input_ids"], token_strings, kept["offset_mapping"],
                kept["special_tokens_mask"], kept["token_type_ids"])):
            start, end = offset
            assert 0 <= start <= end <= len(text), "Offsets do not fit Python codepoint input"
            token_rows.append({"position": position, "token_id": token_id, "token": token,
                               "offset": [start, end], "source_slice": text[start:end],
                               "template_special": bool(special), "token_type_id": type_id,
                               "special_id_from_content": token_id in tokenizer.all_special_ids and not special,
                               "source_literal_special": not special and token in tokenizer.all_special_tokens
                               and text[start:end] == token,
                               "region": "template" if special else "prefix" if end <= len(prefix)
                               else row["role"] if start >= len(prefix) else "prefix_body_boundary"})
        dropped = [{"token_id": i, "offset": list(offset), "source_slice": text[offset[0]:offset[1]]}
                   for i, offset in full_content[len(kept_content):]]
        observed.append({"id": row["id"], "role": row["role"], "raw_text": row["text"], "encoder_input": text,
                         "prefix_codepoints": len(prefix), "raw_is_blank": not row["text"].strip(),
                         "full_token_count": len(full["input_ids"]), "kept_token_count": len(kept["input_ids"]),
                         "truncated": len(full_content) > len(kept_content), "full_encoding": full,
                         "kept_encoding": kept, "token_rows": token_rows, "overflow": dropped})
    by_id = {row["id"]: row for row in observed}
    assert not any(row["source_literal_special"] for row in by_id["ascii-case"]["token_rows"])
    assert sum(row["source_literal_special"] for row in by_id["literal-special"]["token_rows"]) == 3
    assert sum(row["source_literal_special"] for row in by_id["literal-mask"]["token_rows"]) == 1
    comparison_input = by_id[config["comparison"]["text_id"]]["raw_text"]
    changed_text = comparison_input.strip().lower()
    comparison = {"raw_text": comparison_input, "strip_lower_text": changed_text,
                  "raw_ids": list(tokenizer(comparison_input, add_special_tokens=True)["input_ids"]),
                  "strip_lower_ids": list(tokenizer(changed_text, add_special_tokens=True)["input_ids"])}
    comparison["same_ids"] = comparison["raw_ids"] == comparison["strip_lower_ids"]
    pair_input = config["pair_probe"]
    pair_encoding = dict(tokenizer(pair_input["first"], pair_input["second"], **base_kwargs))
    batch_texts = [by_id[name]["encoder_input"] for name in ["plain", "literal-special", "empty", "query-prefix"]]
    batch = dict(tokenizer(batch_texts, truncation=True, max_length=config["max_length"], padding=True, **base_kwargs))
    padded_widths = {len(row) for row in batch["input_ids"]}
    assert len(padded_widths) == 1
    for ids, attention in zip(batch["input_ids"], batch["attention_mask"]):
        first_zero = attention.index(0) if 0 in attention else len(attention)
        assert attention == [1] * first_zero + [0] * (len(attention) - first_zero)
        assert all(token_id == tokenizer.pad_token_id for token_id, mask in zip(ids, attention) if mask == 0)
    report = {"scope": config["scope"], "annotation_revision": 2,
              "v1_correction": "Separate unknown-token special IDs from literal special strings in the original input.",
              "run_utc": datetime.now(timezone.utc).isoformat(),
              "input_freeze_commit": "dac329d", "input": identity(INPUT),
              "script": identity(Path(__file__)), "model_revision": config["revision"],
              "tokenizer_sources": source_files, "versions": versions,
              "tokenizer_class": type(tokenizer).__name__, "vocab_size": tokenizer.vocab_size,
              "normalizer": json.loads(tokenizer.backend_tokenizer.normalizer.__getstate__()),
              "config": {k: config[k] for k in ["do_lower_case", "padding_side", "truncation_side", "max_length", "query_prefix"]},
              "observations": observed, "comparison": comparison,
              "pair": {"inputs": pair_input, "encoding": pair_encoding},
              "batch": {"inputs": batch_texts, "encoding": batch},
              "structural_checks_passed": True, "model_forward_or_training": False}
    with OUTPUT.open("xb") as stream:
        stream.write((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    print(json.dumps({"output": OUTPUT.relative_to(ROOT).as_posix(), "inputs": len(observed),
                      "counts": [[r["id"], r["full_token_count"], r["kept_token_count"], len(r["overflow"])] for r in observed],
                      "comparison": comparison, "structural_checks_passed": True,
                      "model_forward_or_training": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
