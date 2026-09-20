"""Inspect saved SFT data, inference metadata and exact checkpoint states; no forward/train."""
import hashlib
import json
import math
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/54-small-sft"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def same(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and a.dtype == b.dtype and a.shape == b.shape and torch.equal(a, b)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b

data = read(LAB / "data/dialogues.json")
vocabulary = read(LAB / "vocabulary.json")
lookup = {c: i for i, c in enumerate(vocabulary)}
v1, v2 = LAB / "outputs/comparison-v1", LAB / "outputs/comparison-v2"
first, final = read(v1 / "report.json"), read(v2 / "report.json")
assert {k: v for k, v in first.items() if k != "selection_file_sha256"} == {
    k: v for k, v in final.items() if k not in ("selection_file_sha256", "evaluation_history")}
history = final["evaluation_history"]
assert history["v2_is_first_blind_heldout"] is False
assert history["first_preheldout_selection"]["sha256"] == sha(v1 / "selection-before-heldout.json")
assert history["first_comparison_report_sha256"] == sha(v1 / "report.json")
assert history["first_reporting_source_sha256"] == sha(ROOT / history["first_reporting_source_archive"])

expected_answers = {}
counts = {}
for split in ("train", "validation", "test"):
    answers, input_count = [], 0
    for example in data["examples"]:
        if example["split"] != split:
            continue
        ids = [2]
        for i, msg in enumerate(example["messages"]):
            ids.append(284 if i % 2 else 283)
            targets = [lookup.get(c, 1) for c in msg["content"]] + [285]
            if i % 2:
                answers.append({"conversation": example["id"], "knowledge_group": example["knowledge_group"],
                                "message_index": i, "prompt_ids": ids.copy(),
                                "reference_original_string": msg["content"], "reference_mapped_ids": targets})
            ids.extend(targets)
        input_count += len(ids) - 1
    expected_answers[split] = answers
    content = sum(len(a["reference_original_string"]) for a in answers)
    unknown = sum(a["reference_mapped_ids"].count(1) for a in answers)
    known = sum(1 not in a["reference_mapped_ids"] for a in answers)
    counts[split] = {"input": input_count, "content": content, "EOT": len(answers), "unknown": unknown}
    assert final["coverage"][split] == {
        "answer_turns": len(answers), "answer_content_characters": content,
        "known_content_characters": content - unknown, "character_position_coverage": (content - unknown) / content,
        "fully_encodable_answers": known, "raw_string_EM_vocabulary_ceiling": known / len(answers)}

trajectory_count = 0
summary = {}
for model_name, splits in final["new_task"].items():
    summary[model_name] = {}
    for split, values in splits.items():
        nll = values["assistant_NLL"]
        c = counts[split]
        assert (nll["content_targets"], nll["eot_targets"], nll["targets"], nll["unknown_targets"]) == (
            c["content"], c["EOT"], c["content"] + c["EOT"], c["unknown"])
        assert math.isclose(nll["content_nll_sum"] + nll["eot_nll_sum"], nll["nll_sum"], abs_tol=2e-12)
        assert math.isclose(math.exp(nll["mean_nll"]), nll["perplexity"], abs_tol=2e-12)
        records = values["generation"]["records"]
        assert len(records) == len(expected_answers[split])
        for expected, actual in zip(expected_answers[split], records):
            assert all(actual[k] == v for k, v in expected.items())
            length, output = len(expected["prompt_ids"]), actual["new_token_ids"]
            cap = min(12, 33 - length)
            assert actual["prefix_length"] == length and actual["cap"] == cap
            assert 1 <= len(output) <= cap and all(0 <= t < 325 for t in output)
            assert actual["forward_lengths"] == list(range(length, length + len(output)))
            assert 285 not in output[:-1]
            stopped = output[-1] == 285
            reason = "EOT" if stopped else ("context_limit" if length + len(output) == 33 else "max_new_tokens")
            assert actual["stopped_on_EOT"] == stopped and actual["stop_reason"] == reason
            assert stopped or len(output) == cap
            assert actual["gold_history_context"] is True and actual["raw_full_vocabulary_greedy"] is True
            assert actual["filtered_token_ids"] == []
            content_ids = output[:-1] if stopped else output
            decoded = "".join("〈未知〉" if t == 1 else vocabulary[t] for t in content_ids)
            assert actual["decoded_content"] == decoded
            invalid = any(t in (0, 1, 2, 3, 283, 284) for t in content_ids)
            assert actual["invalid_protocol_or_UNK_content"] == invalid
            assert actual["raw_string_exact_match"] == (stopped and not invalid and decoded == expected["reference_original_string"])
            assert actual["UNK_normalized_token_exact_match"] == (stopped and output == expected["reference_mapped_ids"])
            trajectory_count += 1
        summary[model_name][split] = {"mean_NLL": nll["mean_nll"], "raw_EM": values["generation"]["raw_string_EM_count"], "answers": len(records)}

checkpoint_checks = []
for branch, folder in [("full_sequence", "full-v1"), ("assistant_only", "assistant-v1")]:
    run = read(LAB / "outputs" / folder / "report.json")
    evaluations = run["evaluations_common_assistant"]
    best = min(evaluations, key=lambda item: item["validation"]["mean_nll"])
    assert run["selected_step"] == best["step"]
    assert len(run["history"]) == 240
    budget = final["training_budget"][branch]
    assert budget["input_presentations"] == counts["train"]["input"] * 40 == 21040
    assert budget["scored_target_presentations"] == (21040 if branch == "full_sequence" else 6600)
    for step in (83, 84, 85, 240):
        left_path = LAB / "outputs" / folder / ("last.pt" if step == 240 else f"step-{step}.pt")
        right_dir = LAB / "outputs/resume-audit-v1" / (branch + ("-step83" if step == 83 else "-resumed240"))
        right_path = right_dir / ("last.pt" if step in (83, 240) else f"step-{step}.pt")
        left = torch.load(left_path, weights_only=True, map_location="cpu")
        right = torch.load(right_path, weights_only=True, map_location="cpu")
        assert same(left, right), (branch, step)
        checkpoint_checks.append({"branch": branch, "step": step, "all_state_equal": True})
for name in final["new_task"]:
    old = torch.load(v1 / (name + ".pt"), weights_only=True, map_location="cpu")
    new = torch.load(v2 / (name + ".pt"), weights_only=True, map_location="cpu")
    assert same({k: v for k, v in old.items() if k != "lineage"}, {k: v for k, v in new.items() if k != "lineage"})
    branch = "assistant_only" if name == "selected_assistant_only" else "full_sequence"
    assert new["lineage"] == final["source_identities"][branch]
assert trajectory_count == 180
result = {"kind": "root saved-artifact audit, no model forward or training", "raw_data_counts": counts,
          "trajectory_metadata_checked": trajectory_count, "metrics": summary, "checkpoint_pairs": checkpoint_checks,
          "v1_v2_all_numerical_fields_equal": True, "v2_lineage_verified": True,
          "source_sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in [Path(__file__), v1 / "report.json", v2 / "report.json", LAB / "data/dialogues.json", LAB / "vocabulary.json"]}}
with (ROOT / "research/reading/sft-root-saved-audit.json").open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(result, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(json.dumps({k: v for k, v in result.items() if k not in ("metrics", "source_sha256")}, ensure_ascii=False))
