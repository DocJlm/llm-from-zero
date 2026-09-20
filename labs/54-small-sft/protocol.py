"""Original character-chat protocol. No model or optimizer in this module."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAD, UNK, BOS, OLD_EOS = range(4)
USER, ASSISTANT, EOT = 283, 284, 285
IGNORE = -100
BRANCHES = ("full_sequence", "assistant_only")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def validate_data(data):
    if not isinstance(data, dict) or not isinstance(data.get("groups"), list) or not isinstance(data.get("examples"), list):
        raise ValueError("data requires groups and examples")
    groups = {}
    for group in data["groups"]:
        if (not isinstance(group, dict) or set(group) != {"id", "split", "knowledge"}
                or not isinstance(group["id"], str) or not group["id"] or group["id"] in groups
                or group["split"] not in ("train", "validation", "test")):
            raise ValueError("invalid/duplicate knowledge group")
        groups[group["id"]] = group["split"]
    seen = set()
    for row in data["examples"]:
        if not isinstance(row, dict) or set(row) != {"id", "split", "knowledge_group", "messages"}:
            raise ValueError("invalid example fields")
        if not isinstance(row["id"], str) or not row["id"] or row["id"] in seen:
            raise ValueError("duplicate/empty example id")
        seen.add(row["id"])
        if row["knowledge_group"] not in groups or row["split"] != groups[row["knowledge_group"]]:
            raise ValueError("knowledge group must stay in one split")
        messages = row["messages"]
        if not isinstance(messages, list) or len(messages) not in (2, 4):
            raise ValueError("only complete one/two-turn conversations are supported")
        for index, message in enumerate(messages):
            if not isinstance(message, dict) or set(message) != {"role", "content"}:
                raise ValueError("message needs role/content")
            if message["role"] != ("user" if index % 2 == 0 else "assistant"):
                raise ValueError("roles must alternate user/assistant")
            text = message["content"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError("empty message/answer is not supported")
            if any(ord(c) < 32 or 127 <= ord(c) < 160 for c in text):
                raise ValueError("control characters in message")
            if any(token in text for token in ("<pad>", "<unk>", "<bos>", "<eos>", "<user>", "<assistant>", "<eot>")):
                raise ValueError("protocol token text may not appear inside content")
        if 1 + sum(2 + len(m["content"]) for m in messages) > 33:
            raise ValueError("conversation exceeds full length33; no truncation")
    if any(not any(x["split"] == split for x in data["examples"]) for split in ("train", "validation", "test")):
        raise ValueError("all three splits need examples")


def build_vocabulary(data, old_vocabulary):
    validate_data(data)
    characters = {c for row in data["examples"] if row["split"] == "train" for m in row["messages"] for c in m["content"]}
    return list(old_vocabulary) + ["<user>", "<assistant>", "<eot>"] + sorted(characters - set(old_vocabulary))


def compile_example(example, vocabulary):
    lookup = {token: i for i, token in enumerate(vocabulary)}
    ids, answer_mask, kind = [BOS], [False], ["boundary"]
    unknown, answers = [], []
    for index, message in enumerate(example["messages"]):
        is_answer = message["role"] == "assistant"
        ids.append(ASSISTANT if is_answer else USER)
        answer_mask.append(False)
        kind.append("role")
        prompt = ids.copy()
        content_ids = []
        for pos, character in enumerate(message["content"]):
            token = lookup.get(character, UNK)
            content_ids.append(token)
            ids.append(token)
            answer_mask.append(is_answer)
            kind.append("answer_content" if is_answer else "user_content")
            if token == UNK:
                unknown.append({"message_index": index, "character_position": pos, "character": character,
                                "full_position": len(ids) - 1, "is_assistant": is_answer})
        ids.append(EOT)
        answer_mask.append(is_answer)
        kind.append("answer_EOT" if is_answer else "user_EOT")
        if is_answer:
            answers.append({"message_index": index, "prompt": prompt, "gold_ids": content_ids + [EOT],
                            "raw_answer": message["content"], "generation_cap": min(12, 33 - len(prompt))})
    if not 1 <= len(ids) - 1 <= 32:
        raise ValueError("conversation exceeds context or is empty")
    labels = [token if scored else IGNORE for token, scored in zip(ids, answer_mask)]
    if not any(x != IGNORE for x in labels[1:]):
        raise ValueError("no assistant target tokens")
    if example["split"] == "train" and unknown:
        raise ValueError("training vocabulary must cover every training character")
    return {"id": example["id"], "split": example["split"], "knowledge_group": example["knowledge_group"],
            "full_ids": ids, "inputs": ids[:-1], "full_sequence": ids[1:], "assistant_only": labels[1:],
            "target_kind": kind[1:], "unknowns": unknown, "answers": answers}


def make_samples(data, vocabulary):
    validate_data(data)
    result = {split: [] for split in ("train", "validation", "test")}
    for example in data["examples"]:
        result[example["split"]].append(compile_example(example, vocabulary))
    return result


def collate(rows, branch, padding="right"):
    if branch not in BRANCHES or padding != "right" or not rows:
        raise ValueError("nonempty batch, known objective and right padding required")
    length = max(len(row["inputs"]) for row in rows)
    if not 1 <= length <= 32:
        raise ValueError("input length outside1..32")
    inputs = torch.full((len(rows), length), PAD, dtype=torch.long)
    targets = torch.full_like(inputs, IGNORE)
    for i, row in enumerate(rows):
        if len(row["inputs"]) != len(row[branch]) or not row["inputs"]:
            raise ValueError("unaligned/empty input and target")
        n = len(row["inputs"])
        inputs[i, :n] = torch.tensor(row["inputs"], dtype=torch.long)
        targets[i, :n] = torch.tensor(row[branch], dtype=torch.long)
    if not torch.any(targets != IGNORE):
        raise ValueError("no scored targets; optimizer must not update")
    return inputs, targets


def target_counts(rows, width=None):
    inputs = sum(len(row["inputs"]) for row in rows)
    return {"input_tokens": inputs, "full_sequence_targets": sum(len(r["full_sequence"]) for r in rows),
            "assistant_only_targets": sum(sum(x != IGNORE for x in r["assistant_only"]) for r in rows),
            "padding_positions": 0 if width is None else len(rows) * width - inputs}


def evaluate(model, rows, batch_size=4):
    """Common assistant metric, not the branch's optimization mask."""
    flags = [(module, module.training) for module in model.modules()]
    sums, count, unknown = [], 0, 0
    content_sum, content_count, eot_sum, eot_count = [], 0, [], 0
    try:
        model.eval()
        with torch.no_grad():
            for start in range(0, len(rows), batch_size):
                batch = rows[start:start + batch_size]
                inputs, targets = collate(batch, "assistant_only")
                logits = model(inputs)
                losses = F.cross_entropy(logits.flatten(0, 1), targets.flatten(), ignore_index=IGNORE, reduction="none").reshape(targets.shape)
                sums.append(float(losses.sum()))
                count += int((targets != IGNORE).sum())
                unknown += int((targets == UNK).sum())
                for i, row in enumerate(batch):
                    for j, label in enumerate(row["assistant_only"]):
                        if label == IGNORE:
                            continue
                        if row["target_kind"][j] == "answer_EOT":
                            eot_sum.append(float(losses[i, j])); eot_count += 1
                        else:
                            content_sum.append(float(losses[i, j])); content_count += 1
    finally:
        for module, flag in flags:
            module.training = flag
    if not count:
        raise ValueError("empty evaluation target set")
    total = math.fsum(sums)
    return {"nll_sum": total, "targets": count, "mean_nll": total / count, "perplexity": math.exp(total / count),
            "unknown_targets": unknown, "content_nll_sum": math.fsum(content_sum), "content_targets": content_count,
            "eot_nll_sum": math.fsum(eot_sum), "eot_targets": eot_count}


def baseline(rows, training_rows, vocabulary_size):
    counts = [0] * vocabulary_size
    for row in training_rows:
        for token in row["assistant_only"]:
            if token != IGNORE:
                counts[token] += 1
    denominator = sum(counts) + vocabulary_size
    targets = [t for row in rows for t in row["assistant_only"] if t != IGNORE]
    total = math.fsum(-math.log((counts[t] + 1) / denominator) for t in targets)
    return {"targets": len(targets), "uniform_mean_nll": math.log(vocabulary_size),
            "unigram_nll_sum": total, "unigram_mean_nll": total / len(targets),
            "training_assistant_counts": counts, "training_assistant_targets": sum(counts), "denominator": denominator}
