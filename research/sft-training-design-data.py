"""Author/inspect a proposed Lab54 dataset. DESIGN ONLY: no forward or training.

The text and group splits are written before any SFT run. This script only
materializes those decisions, counts protocol positions, and reads a trusted
local Lab30 checkpoint with weights_only=True.
"""
import hashlib
import json
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading"
OLD = ROOT / "labs/30-first-lm-training/outputs/formal-20260920"
CHECKPOINT_SHA = "9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b"

# Each group has a single-turn item and a two-turn item. A group stays in one split.
# Messages are newly authored; no old Lab30 sentence is converted into this dataset.
GROUPS = [
    ("train", "integer_type", "整数与小数部分", ["整数有小数部分吗？", "没有。"],
     ["整数是什么？", "没有小数部分的数。", "零也是吗？", "是。"]),
    ("train", "string_text", "字符串表示文字", ["字符串表示什么？", "文字。"],
     ["字符串表示？", "文字。", "数字能当文字吗？", "能。"]),
    ("train", "boolean_values", "布尔真值与否定", ["布尔值有几种？", "两种，真和假。"],
     ["布尔值呢？", "真或假。", "真的否定呢？", "假。"]),
    ("train", "dictionary_lookup", "字典按键取值", ["字典按什么取值？", "按键。"],
     ["字典怎样取值？", "按键。", "键对应什么？", "值。"]),
    ("train", "tuple_immutable", "元组元素绑定不可改", ["元组能换元素吗？", "不能。"],
     ["元组元素能换吗？", "不能。", "要换内容呢？", "建新元组。"]),
    ("train", "set_duplicates", "集合元素去重", ["集合会保留重复值吗？", "不会。"],
     ["集合保留重复吗？", "不保留。", "同值放两次呢？", "只留一个。"]),
    ("train", "code_comment", "代码注释不参与执行", ["代码注释会执行吗？", "不会。"],
     ["注释执行吗？", "不执行。", "给谁看？", "给读代码的人看。"]),
    ("train", "list_append", "列表追加的位置", ["追加把新项放在哪？", "列表末尾。"],
     ["列表追加到哪？", "末尾。", "长度会怎样？", "增加一。"]),
    ("train", "container_length", "容器长度计数", ["长度表示列表有几项吗？", "是。"],
     ["空列表长度？", "零。", "有两项呢？", "二。"]),
    ("train", "range_right", "范围序列不含结束值", ["范围序列含结束值吗？", "不含。"],
     ["从零到三不含三？", "零、一、二。", "共有几项？", "三项。"]),
    ("train", "integer_remainder", "整数余数", ["七除以三余几？", "余一。"],
     ["五除以二余几？", "一。", "六除以二呢？", "余零。"]),
    ("train", "positive_floor_division", "正整数整除结果", ["七整除三得几？", "二。"],
     ["五整除二？", "二。", "要保留余数吗？", "整除不保留。"]),
    ("validation", "assignment", "赋值将值绑定到变量名", ["赋值把值交给谁？", "变量名。"],
     ["赋值给谁？", "变量名。", "是检查相等吗？", "不是。"]),
    ("validation", "block_indentation", "代码块以缩进分层", ["代码块靠什么分层？", "缩进。"],
     ["代码块如何分层？", "靠缩进。", "同层要怎样？", "缩进一致。"]),
    ("validation", "zero_divisor", "除数不能为零", ["除数可以是零吗？", "不可以。"],
     ["一除以零呢？", "会报错。", "先检查什么？", "除数是否为零。"]),
    ("validation", "logical_and", "布尔与要求两边都真", ["真和假做逻辑与？", "假。"],
     ["逻辑与何时真？", "两边都真。", "有一边假呢？", "结果为假。"]),
    ("test", "byte_bits", "一字节八位", ["一个字节有几位？", "八位。"],
     ["一字节几位？", "八位。", "两个字节呢？", "十六位。"]),
    ("test", "matrix_transpose", "矩阵转置交换行列", ["转置把行变成什么？", "列。"],
     ["矩阵转置呢？", "行列互换。", "列变成什么？", "行。"]),
    ("test", "decimal_carry", "十进制满十进一", ["十进制满几进一？", "满十。"],
     ["九加一呢？", "十。", "要进位吗？", "要。"]),
    ("test", "absolute_value", "绝对值为到零的距离", ["负二的绝对值？", "二。"],
     ["绝对值会负吗？", "不会。", "零的绝对值？", "零。"]),
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    path = OUT / name
    encoded = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        assert path.read_bytes() == encoded, f"Refusing to replace different design artifact: {path}"
    else:
        path.write_bytes(encoded)
    return digest(path)


def main():
    old_vocab = json.loads((OLD / "vocabulary.json").read_text(encoding="utf-8"))
    assert len(old_vocab) == 283 and old_vocab[:4] == ["<pad>", "<unk>", "<bos>", "<eos>"]
    checkpoint_path = OLD / "best-for-generation.pt"
    assert digest(checkpoint_path) == CHECKPOINT_SHA
    state = torch.load(checkpoint_path, weights_only=True, map_location="cpu")
    assert state["schema"] == "lab30-inference-v1" and state["step"] == 60
    assert state["vocabulary"] == old_vocab
    assert sum(t.numel() for t in state["model"].values()) == 44608
    assert "optimizer" not in state and "sampler" not in state

    examples, group_rows = [], []
    for split, group, knowledge, single, multi in GROUPS:
        group_rows.append({"id": group, "split": split, "knowledge": knowledge})
        for form, content in [("single", single), ("two_turn", multi)]:
            examples.append({"id": f"{group}-{form}", "split": split, "knowledge_group": group,
                             "messages": [{"role": "user" if i % 2 == 0 else "assistant", "content": text}
                                          for i, text in enumerate(content)]})
    data = {"schema": "lab54-proposed-data-v1", "status": "design_only_not_trained",
            "provenance": "Original text authored for this design before SFT; not copied from Lab30 corpus or upstream tutorials.",
            "split_unit": "manual knowledge group; both paraphrases/turn forms remain in the same split",
            "groups": group_rows, "examples": examples}
    specials = ["<user>", "<assistant>", "<eot>"]
    train_characters = {c for row in examples if row["split"] == "train" for m in row["messages"] for c in m["content"]}
    additions = sorted(train_characters - set(old_vocab))
    vocabulary = old_vocab + specials + additions
    lookup = {v: i for i, v in enumerate(vocabulary)}
    rows = []
    for example in examples:
        full = [2]
        mask = [0]
        unknown = []
        for turn, message in enumerate(example["messages"]):
            assistant = message["role"] == "assistant"
            full.append(lookup["<assistant>" if assistant else "<user>"])
            mask.append(0)
            for pos, c in enumerate(message["content"]):
                token = lookup.get(c, 1)
                full.append(token)
                mask.append(int(assistant))
                if token == 1:
                    unknown.append({"message_index": turn, "position": pos, "character": c,
                                    "is_assistant": assistant})
            full.append(lookup["<eot>"])
            mask.append(int(assistant))
        assert len(full) - 1 <= 32, (example["id"], len(full))
        assert sum(mask[1:]) > 0
        if example["split"] == "train":
            assert not unknown
        rows.append({"id": example["id"], "split": example["split"], "knowledge_group": example["knowledge_group"],
                     "full_ids": full, "assistant_target_mask_before_shift": mask,
                     "input_length": len(full) - 1, "full_sequence_targets": len(full) - 1,
                     "assistant_only_targets": sum(mask[1:]), "unknowns": unknown})
    summaries = {}
    for split in ["train", "validation", "test"]:
        subset = [r for r in rows if r["split"] == split]
        summaries[split] = {"conversations": len(subset), "knowledge_groups": len({r["knowledge_group"] for r in subset}),
                            "min_input_length": min(r["input_length"] for r in subset),
                            "max_input_length": max(r["input_length"] for r in subset),
                            "full_sequence_targets": sum(r["full_sequence_targets"] for r in subset),
                            "assistant_only_targets": sum(r["assistant_only_targets"] for r in subset),
                            "oov_content_positions": sum(len(r["unknowns"]) for r in subset),
                            "oov_assistant_targets": sum(sum(u["is_assistant"] for u in r["unknowns"]) for r in subset)}
    parameter_count = 26496 + 64 * len(vocabulary)
    metadata = {"schema": "sft-training-design-inspection-v1", "execution_scope": "hashing, checkpoint metadata/tensor shape inspection, data/protocol counts only; no model forward, optimizer, gradients or SFT",
                "base_checkpoint_sha256": CHECKPOINT_SHA, "base_keys": sorted(state), "base_step": state["step"],
                "base_model_config": state["model_config"], "base_identity": state["identity"],
                "base_unique_parameters": 44608, "base_weight_dtype": sorted({str(t.dtype) for t in state["model"].values()}),
                "base_tensor_shapes": {k: list(v.shape) for k, v in state["model"].items()},
                "proposed_vocabulary_size": len(vocabulary), "new_protocol_tokens": specials,
                "new_train_characters": additions, "new_rows": len(vocabulary) - 283,
                "proposed_parameter_count": parameter_count,
                "four_float64_parameter_shaped_arrays_bytes_not_peak": 32 * parameter_count,
                "split_counts": summaries, "examples": rows}
    hashes = {
        "data": save("sft-training-design-data.json", data),
        "vocabulary": save("sft-training-design-vocabulary.json", vocabulary),
        "inspection": save("sft-training-design-inspection.json", metadata),
    }
    print(json.dumps({"hashes": hashes, "vocabulary_size": len(vocabulary), "parameters": parameter_count,
                      "splits": summaries}, ensure_ascii=False))


if __name__ == "__main__":
    main()
