"""Write the complete small arithmetic/tokenizer inputs before probe implementation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def save(name, obj):
    with (ROOT / name).open("xb") as stream:
        stream.write((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


arithmetic = {
    "schema_version": "rerank-hand-probe-input-v1",
    "provenance": "Author-constructed lists and score units, not retrieved/model outputs.",
    "routes": {"lexical": ["T01", "T02", "T03"], "dense": ["T05", "T03", "T01"]},
    "constants": [0, 60], "rank_base": 1, "missing_contribution": 0,
    "tie_break": "doc_id ascending, after exact Fraction score",
    "duplicate_route_demo": {"new_name": "lexical_copy", "copies": "lexical"},
    "scaling_demo": {
        "document_ids": ["A", "B"], "sparse": [1, 0], "dense": [0.1, 0.9],
        "dense_weight": 0.5, "sparse_unit_multipliers": [1, 0.01],
        "constant_column": [7, 7], "constant_minmax_policy": "zero for every present member"
    },
    "candidate_ceiling": {"relevant": ["T01", "T05"], "input_pool": ["T01", "T02", "T03"], "final_k": 2},
    "bce_examples": [{"logit": 0, "label": 1}, {"logit": 2, "label": 0}, {"logit": -2, "label": 1}, {"logit": 1000, "label": 0}],
    "single_sided_sign_test_check": {"trials": 7, "at_least_wins": 6, "null_win_probability": 0.5},
}
save("research/application-rerank-hand-inputs.json", arithmetic)
cases = [
    ("short", "甲组的权重一共调了几轮？", "甲组训练记录：更新次数为8，学习率为0.1。", 512, "only_second"),
    ("literal_pad", "<pad>", "文字原样包含<pad>和<mask>。", 512, "only_second"),
    ("empty_query", "", "甲组训练记录：更新次数为8。", 512, "only_second"),
    ("empty_document", "更新次数是多少？", "", 512, "only_second"),
    ("whitespace", " \t\n", " \t\n", 512, "only_second"),
    ("nul", "\u0000", "\u0000", 512, "only_second"),
    ("mixed_case", "GPU和gpu是否相同？", "GPU gpu Gpu", 512, "only_second"),
    ("unicode", "ＡＢＣ和ABC e\u0301 é", "学习率：０．１ / 0.1", 512, "only_second"),
    ("long_document", "甲组完成了吗？", "甲" * 520 + "否", 512, "only_second"),
    ("long_query_only_second", "甲" * 520 + "否", "乙组记录。", 512, "only_second"),
    ("long_both_longest", "甲" * 520 + "否", "乙" * 520 + "是", 512, "longest_first"),
    ("tiny_budget", "甲组训练", "乙组训练", 6, "only_second"),
    ("short_reversed", "甲组训练记录：更新次数为8，学习率为0.1。", "甲组的权重一共调了几轮？", 512, "only_second"),
]
base = ROOT / ".references/application-rerank-sources/bge-reranker-base"
files = [{"name": p.name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
         for p in sorted(base.iterdir()) if p.name in ["config.json", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json", "sentencepiece.bpe.model"]]
tokenizer = {
    "schema_version": "rerank-tokenizer-probe-input-v1",
    "model_id": "BAAI/bge-reranker-base", "revision": "2cfc18c9415c912f9d8155881c133215df768a70",
    "file_bindings": files, "runtime": {"transformers": "4.57.3", "tokenizers": "0.22.1"},
    "settings": {"use_fast": True, "local_files_only": True, "padding_side": "right", "truncation_side": "right"},
    "cases": [{"id": cid, "query": q, "document": d, "max_length": length, "truncation": mode} for cid, q, d, length, mode in cases],
    "batch_case_ids": ["short", "literal_pad", "empty_document"],
    "expected_scope": "Record actual IDs, masks, sequence IDs, offsets, template, pre/post lengths and explicit tokenizer errors. No semantic ranking expectations or model forward."
}
save("research/application-rerank-tokenizer-inputs.json", tokenizer)
print(json.dumps({"arithmetic": "author hand inputs frozen", "tokenizer_cases": len(cases), "bound_files": len(files),
                  "model_inference": False}, ensure_ascii=False))
