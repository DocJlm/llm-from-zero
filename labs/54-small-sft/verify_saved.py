"""Independent chat targets and stdlib NLL; inherited Lab30 functional forward.

Does not call protocol.compile_example/evaluate/generation or TinyDecoder.forward
to recompute metrics. Reuses the fixed original Lab30 manual_forward function;
this is not a newly independent implementation of the whole Transformer.
"""
import argparse
import ast
from collections import Counter
import copy
import json
import math
from pathlib import Path
import subprocess
import sys

import torch
from torch.nn import functional as F

import protocol as p
import train as lab
import reports


def load_inherited_forward():
    relative = "labs/30-first-lm-training/verify_saved_run.py"
    reading = p.read_json(p.ROOT / "research/reading/sft-training-design-protocol-audit.json")
    expected = next(row["sha256"] for row in reading["sources_read_or_inspected"] if row["path"] == relative)
    source = p.ROOT / relative
    if p.sha(source) != expected:
        raise ValueError("inherited Lab30 functional forward source changed")
    tree = ast.parse(source.read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "manual_forward")
    namespace = {"torch": torch, "F": F, "math": math}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), namespace)
    return namespace["manual_forward"], {"path": relative, "sha256": expected, "lines": [function.lineno, function.end_lineno]}


def reconstruct(data, vocabulary):
    """Independent list of scored (prediction position,target) from raw messages."""
    lookup = {token: index for index, token in enumerate(vocabulary)}
    rows = []
    for example in data["examples"]:
        tokens, scored, answers = [2], [], []
        for message_index, message in enumerate(example["messages"]):
            assistant = message["role"] == "assistant"
            tokens.append(284 if assistant else 283)
            prompt = list(tokens)
            content = [lookup.get(char, 1) for char in message["content"]]
            for target in content + [285]:
                if assistant:
                    scored.append((len(tokens) - 1, target))
                tokens.append(target)
            if assistant:
                answers.append({"message_index": message_index, "prompt": prompt, "gold": content + [285],
                                "raw": message["content"]})
        rows.append({"id": example["id"], "split": example["split"], "inputs": tokens[:-1],
                     "tokens": tokens, "scored": scored, "answers": answers})
    return rows


def nll(values, target):
    maximum = max(values)
    return maximum + math.log(math.fsum(math.exp(x - maximum) for x in values)) - values[target]


def close(actual, expected, name, differences, *, atol=2e-9):
    delta = abs(actual - expected)
    differences.append({"name": name, "absolute_error": delta})
    if not math.isclose(actual, expected, rel_tol=2e-11, abs_tol=atol):
        raise AssertionError((name, actual, expected, delta))


def greedy(forward, weights, config, vocabulary, prompt):
    history, output = list(prompt), []
    cap = min(12, 33 - len(history))
    with torch.no_grad():
        for _ in range(cap):
            values = forward(torch.tensor([history]), weights, config)[0, -1].tolist()
            chosen = max(range(len(values)), key=lambda i: values[i])
            output.append(chosen)
            history.append(chosen)
            if chosen == 285:
                break
    return output


def verify(comparison, audit_root):
    lab.decoder.configure_cpu(lab.read_config()["training"]["global_seed"])
    comparison = reports.verify_files(comparison)
    report = p.read_json(comparison / "report.json")
    selection = p.read_json(comparison / "selection-before-heldout.json")
    assert selection["new_heldout_evaluated"] is False and report["new_heldout_evaluated"] is True
    assert p.sha(comparison / "selection-before-heldout.json") == report["selection_file_sha256"]
    assert selection["reporting_source_sha256"] == p.sha(lab.HERE / "reports.py")
    if "evaluation_history" in report:
        history = report["evaluation_history"]
        assert selection["evaluation_history"] == history and history["v2_is_first_blind_heldout"] is False
        original_selection_path = p.ROOT / history["first_preheldout_selection"]["path"]
        assert p.sha(original_selection_path) == history["first_preheldout_selection"]["sha256"]
        original_selection = p.read_json(original_selection_path)
        assert original_selection["new_heldout_evaluated"] is False
        assert original_selection["reporting_source_sha256"] == p.sha(p.ROOT / history["first_reporting_source_archive"])
        original_report = p.read_json(original_selection_path.parent / "report.json")
        assert p.sha(original_selection_path.parent / "report.json") == history["first_comparison_report_sha256"]
        excluded = {"selection_file_sha256", "evaluation_history"}
        assert {k:v for k,v in report.items() if k not in excluded} == {k:v for k,v in original_report.items() if k not in excluded}
    forward, inherited = load_inherited_forward()
    data = p.read_json(lab.HERE / "data/dialogues.json")
    vocabulary = p.read_json(lab.HERE / "vocabulary.json")
    original_vocab = p.read_json(lab.BASE.parent / "vocabulary.json")
    independent_vocab = original_vocab + ["<user>", "<assistant>", "<eot>"] + sorted({c for ex in data["examples"] if ex["split"] == "train" for msg in ex["messages"] for c in msg["content"]} - set(original_vocab))
    assert independent_vocab == vocabulary
    rows = reconstruct(data, vocabulary)
    differences, trajectory_count, target_recomputations = [], 0, 0
    compiled = p.read_json(lab.HERE / "config.json")
    weights_by_name = {}
    for name, entry in selection["models"].items():
        assert p.sha(comparison / entry["file"]) == entry["file_sha256"]
        saved = lab.load_pt(comparison / entry["file"])
        expected_branch = "assistant_only" if name == "selected_assistant_only" else "full_sequence"
        assert saved["lineage"] == report["source_identities"][expected_branch]
        assert saved["vocabulary"] == vocabulary and saved["step"] == entry["step"]
        assert lab.model_hash(saved["model"]) == entry["model_tensor_sha256"]
        weights_by_name[name] = saved
        for split in ("train", "validation", "test"):
            chosen_rows = [r for r in rows if r["split"] == split]
            losses = []
            saved_generation = report["new_task"][name][split]["generation"]
            generation_index, raw_matches, mapped_matches, stops, invalid = 0, 0, 0, 0, 0
            with torch.no_grad():
                for row in chosen_rows:
                    logits = forward(torch.tensor([row["inputs"]]), saved["model"], saved["model_config"])[0].tolist()
                    losses.extend(nll(logits[position], target) for position, target in row["scored"])
                    for answer in row["answers"]:
                        actual = greedy(forward, saved["model"], saved["model_config"], vocabulary, answer["prompt"])
                        expected = saved_generation["records"][generation_index]
                        assert expected["conversation"] == row["id"] and expected["message_index"] == answer["message_index"]
                        assert actual == expected["new_token_ids"]
                        assert expected["prompt_ids"] == answer["prompt"]
                        stopped = bool(actual and actual[-1] == 285)
                        content = actual[:-1] if stopped else actual
                        bad = any(i in (0, 1, 2, 3, 283, 284) for i in content)
                        text = "".join("〈未知〉" if i == 1 else vocabulary[i] for i in content)
                        raw = stopped and not bad and text == answer["raw"]
                        mapped = stopped and actual == answer["gold"]
                        assert expected["raw_string_exact_match"] == raw and expected["UNK_normalized_token_exact_match"] == mapped
                        raw_matches += raw; mapped_matches += mapped; stops += stopped; invalid += bad
                        generation_index += 1; trajectory_count += 1
            metric = report["new_task"][name][split]["assistant_NLL"]
            assert len(losses) == metric["targets"]
            close(math.fsum(losses), metric["nll_sum"], f"{name}/{split}/sum", differences)
            close(math.fsum(losses) / len(losses), metric["mean_nll"], f"{name}/{split}/mean", differences)
            assert (raw_matches, mapped_matches, stops, invalid, generation_index) == (saved_generation["raw_string_EM_count"], saved_generation["UNK_normalized_token_EM_count"], saved_generation["EOT_stop_count"], saved_generation["invalid_protocol_or_UNK_count"], saved_generation["answer_turns"])
            target_recomputations += len(losses)
    # Independent standard-library assistant-frequency baseline.
    counts = Counter(token for row in rows if row["split"] == "train" for _, token in row["scored"])
    denominator = sum(counts.values()) + len(vocabulary)
    assert denominator == 490 and counts[285] == 36
    for split in ("train", "validation", "test"):
        labels = [token for row in rows if row["split"] == split for _, token in row["scored"]]
        losses = [-math.log((counts[token] + 1) / denominator) for token in labels]
        baseline = report["common_assistant_baselines"][split]
        assert baseline["targets"] == len(labels) and baseline["denominator"] == denominator
        close(math.fsum(losses), baseline["unigram_nll_sum"], f"baseline/{split}", differences)
    # Rebuild old target stream with the OLD283 vocabulary, even when SFT knows a former OOV.
    base = lab.load_pt(lab.BASE)
    old_models = {"original_Lab30_step60": base, **weights_by_name}
    documents = [json.loads(line) for line in lab.old.DATA_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    lookup = {t: i for i, t in enumerate(original_vocab)}
    old_targets = 0
    for name, saved in old_models.items():
        for split in ("train", "validation", "test"):
            losses = []
            with torch.no_grad():
                for document in documents:
                    if document["split"] != split:
                        continue
                    tokens = [2] + [lookup.get(c, 1) for c in document["text"]] + [3]
                    for start in range(0, len(tokens) - 1, 32):
                        part = tokens[start:start + 33]
                        logits = forward(torch.tensor([part[:-1]]), saved["model"], saved["model_config"])[0].tolist()
                        losses.extend(nll(values, target) for values, target in zip(logits, part[1:]))
            expected = report["old_domain_probe"]["models"][name][split]
            assert len(losses) == expected["targets"]
            close(math.fsum(losses), expected["nll_sum"], f"old/{name}/{split}", differences)
            old_targets += len(losses)
    # New-process disk recovery is preserved under an explicit audit root.
    audit_root = Path(audit_root).resolve()
    audit_root.mkdir(parents=True, exist_ok=True)
    cwd = audit_root / "foreign-cwd"
    cwd.mkdir(exist_ok=True)
    resume_results = {}
    for branch in ("full_sequence", "assistant_only"):
        # The first archive was written on Windows. Its relative directories
        # refer to members of the same reader package on every platform.
        reference_path = Path(selection["training_runs"][branch]["path"].replace("\\", "/"))
        if not reference_path.is_absolute():
            reference_path = p.ROOT / reference_path
        reports.verify_files(reference_path)
        partial, resumed = audit_root / (branch + "-step83"), audit_root / (branch + "-resumed240")
        commands = [(["--branch", branch, "--until-step", "83", "--output", str(partial)], partial),
                    (["--resume", str(partial / "last.pt"), "--until-step", "240", "--output", str(resumed)], resumed)]
        executed = []
        for arguments, destination in commands:
            if not destination.exists():
                result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab.HERE / "train.py"), *arguments], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
                if result.returncode:
                    raise RuntimeError(result.stderr)
                executed.append(result.stdout.strip())
            reports.verify_files(destination)
        comparisons = {}
        for step, left_path, right_path in [(83, reference_path / "step-83.pt", partial / "last.pt"),
                                            (84, reference_path / "step-84.pt", resumed / "step-84.pt"),
                                            (85, reference_path / "step-85.pt", resumed / "step-85.pt"),
                                            (240, reference_path / "last.pt", resumed / "last.pt")]:
            left, right = lab.load_pt(left_path), lab.load_pt(right_path)
            assert lab.old.equal_state(left, right), f"{branch} step{step} recovery differs"
            comparisons[str(step)] = {"all_checkpoint_state_equal": True, "reference_sha256": p.sha(left_path), "resumed_sha256": p.sha(right_path)}
        # Repeat restore of the same decoded object and compare the next update.
        decoded = lab.load_pt(partial / "last.pt")
        before = copy.deepcopy(decoded)
        first = lab.Trainer.restore(decoded); first.train_until(84)
        second = lab.Trainer.restore(decoded); second.train_until(84)
        assert lab.old.equal_state(decoded, before)
        assert lab.old.equal_state(first.checkpoint(), second.checkpoint())
        repeat = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab.HERE / "train.py"), "--resume", str(partial / "last.pt"), "--until-step", "240", "--output", str(resumed)], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
        assert repeat.returncode == 2 and "already exists" in repeat.stderr
        assert not p.read_json(partial / "report.json")["new_heldout_evaluated"]
        resume_results[branch] = {"steps": comparisons, "new_process_commands_executed_now": executed,
                                  "repeated_restore_does_not_mutate_input": True, "overwrite_rejected": True}
    return {"schema": "lab54-independent-saved-verification-v1", "comparison_report_sha256": p.sha(comparison / "report.json"),
            "verifier_source_sha256": p.sha(Path(__file__)), "inherited_functional_forward": inherited,
            "new_protocol_target_recomputations": target_recomputations, "old_probe_target_recomputations": old_targets,
            "greedy_trajectories_recomputed": trajectory_count, "metric_differences": differences,
            "maximum_metric_absolute_difference": max(item["absolute_error"] for item in differences),
            "resume": resume_results,
            "scope": "Independent raw-chat targets, stdlib log-sum-exp NLL/baselines and greedy orchestration; fixed inherited Lab30 functional forward, not a new independent whole-model derivation; old suite not run"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, default=lab.HERE / "outputs/comparison-v2")
    parser.add_argument("--audit-root", type=Path, default=lab.HERE / "outputs/resume-audit-v1")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("verification output exists; never overwrite")
    result = verify(args.comparison, args.audit_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lab.write_json(args.output, result)
    print(json.dumps({"new_targets": result["new_protocol_target_recomputations"], "old_targets": result["old_probe_target_recomputations"],
                      "trajectories": result["greedy_trajectories_recomputed"], "max_error": result["maximum_metric_absolute_difference"],
                      "resume_verified": list(result["resume"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
