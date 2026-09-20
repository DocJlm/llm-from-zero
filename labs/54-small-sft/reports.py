"""Final fixed-model evaluation. Selection files are written before heldout use."""
import copy
import json
from pathlib import Path

import torch

import protocol as p
import train as lab


def verify_files(directory):
    directory = Path(directory).resolve()
    hashes = p.read_json(directory / "sha256.json")
    for filename, expected in hashes.items():
        if Path(filename).name != filename or p.sha(directory / filename) != expected:
            raise ValueError(f"saved file SHA mismatch: {filename}")
    return directory


def model_from_weights(config, weights):
    with torch.random.fork_rng(devices=[]):
        model = lab.decoder.TinyDecoder(lab.decoder.Config(**config))
    lab.validate_weights(weights, model)
    model.load_state_dict(weights)
    return model.eval()


def generate(model, vocabulary, prompt, *, max_new_tokens=12):
    if not isinstance(prompt, list) or not 1 <= len(prompt) <= 32 or any(type(i) is not int or not 0 <= i < len(vocabulary) for i in prompt):
        raise ValueError("prompt must be valid IDs with length1..32")
    if type(max_new_tokens) is not int or not 1 <= max_new_tokens <= 12:
        raise ValueError("generation budget must be1..12")
    cap = min(max_new_tokens, 33 - len(prompt))
    history, output, forward_lengths = prompt.copy(), [], []
    with lab.old.evaluation_mode(model):
        for _ in range(cap):
            if len(history) > 32:
                raise AssertionError("no crop or position reset allowed")
            forward_lengths.append(len(history))
            token = int(model(torch.tensor([history], dtype=torch.long))[0, -1].argmax())
            output.append(token)
            history.append(token)
            if token == p.EOT:
                break
    stopped = bool(output and output[-1] == p.EOT)
    reason = "EOT" if stopped else ("context_limit" if len(history) == 33 else "max_new_tokens")
    content = output[:-1] if stopped else output
    invalid = any(i in (p.PAD, p.UNK, p.BOS, p.OLD_EOS, p.USER, p.ASSISTANT) for i in content)
    decoded = "".join("〈未知〉" if i == p.UNK else vocabulary[i] for i in content)
    return {"prompt_ids": prompt, "prefix_length": len(prompt), "cap": cap, "new_token_ids": output,
            "decoded_content": decoded, "stopped_on_EOT": stopped, "stop_reason": reason,
            "invalid_protocol_or_UNK_content": invalid, "forward_lengths": forward_lengths,
            "raw_full_vocabulary_greedy": True, "filtered_token_ids": []}


def generation_suite(model, vocabulary, rows):
    records = []
    for row in rows:
        for answer in row["answers"]:
            result = generate(model, vocabulary, answer["prompt"])
            raw_em = (result["stopped_on_EOT"] and not result["invalid_protocol_or_UNK_content"]
                      and result["decoded_content"] == answer["raw_answer"])
            token_em = result["stopped_on_EOT"] and result["new_token_ids"] == answer["gold_ids"]
            records.append({"conversation": row["id"], "knowledge_group": row["knowledge_group"],
                            "message_index": answer["message_index"], "gold_history_context": True,
                            "reference_original_string": answer["raw_answer"], "reference_mapped_ids": answer["gold_ids"],
                            "raw_string_exact_match": raw_em, "UNK_normalized_token_exact_match": token_em, **result})
    count = len(records)
    return {"answer_turns": count, "raw_string_EM_count": sum(r["raw_string_exact_match"] for r in records),
            "UNK_normalized_token_EM_count": sum(r["UNK_normalized_token_exact_match"] for r in records),
            "EOT_stop_count": sum(r["stopped_on_EOT"] for r in records),
            "invalid_protocol_or_UNK_count": sum(r["invalid_protocol_or_UNK_content"] for r in records), "records": records}


def coverage(rows):
    answers = [answer for row in rows for answer in row["answers"]]
    total = sum(len(a["gold_ids"]) - 1 for a in answers)
    unknown = sum(a["gold_ids"].count(p.UNK) for a in answers)
    known_answers = sum(p.UNK not in a["gold_ids"] for a in answers)
    return {"answer_turns": len(answers), "answer_content_characters": total, "known_content_characters": total - unknown,
            "character_position_coverage": (total - unknown) / total,
            "fully_encodable_answers": known_answers, "raw_string_EM_vocabulary_ceiling": known_answers / len(answers)}


def finalize(full_directory, assistant_directory, output):
    directories = {"full_sequence": verify_files(full_directory), "assistant_only": verify_files(assistant_directory)}
    trainers = {}
    for branch, directory in directories.items():
        trainer = lab.Trainer.restore(lab.load_pt(directory / "last.pt"))
        report = p.read_json(directory / "report.json")
        best = lab.load_pt(directory / "best-for-generation.pt")
        if (trainer.branch != branch or trainer.step != 240 or report["step"] != 240
                or report["identity"] != trainer.identity or best["schema"] != lab.INFERENCE_SCHEMA
                or best["step"] != trainer.best["step"] or not lab.old.equal_state(best["model"], trainer.best["model"])):
            raise ValueError("finalize requires matching complete240-step runs and selected weights")
        trainers[branch] = trainer
    full, assistant = trainers["full_sequence"], trainers["assistant_only"]
    if full.config != assistant.config or not lab.old.equal_state(full.initial_model, assistant.initial_model):
        raise ValueError("branches must share config and expanded initial weights")
    if [r["sample_indices"] for r in full.history] != [r["sample_indices"] for r in assistant.history]:
        raise ValueError("branch exposure schedules differ")
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    weights = {"shared_expanded_step0": full.initial_model,
               "selected_full_sequence": full.best["model"], "selected_assistant_only": assistant.best["model"]}
    steps = {"shared_expanded_step0": 0, "selected_full_sequence": full.best["step"], "selected_assistant_only": assistant.best["step"]}
    selection = {"schema": "lab54-selection-before-heldout-v1", "new_heldout_evaluated": False,
                 "rule": full.config["evaluation"]["selection"], "models": {},
                 "training_runs": {branch: {"path": str(directory.relative_to(p.ROOT)) if directory.is_relative_to(p.ROOT) else str(directory),
                     "last_file_sha256": p.sha(directory / "last.pt"), "report_sha256": p.sha(directory / "report.json")}
                     for branch, directory in directories.items()},
                 "reporting_source_sha256": p.sha(Path(__file__))}
    for name, state in weights.items():
        filename = name + ".pt"
        lineage = assistant.identity if name == "selected_assistant_only" else full.identity
        lab.save_pt(output / filename, {"schema": lab.INFERENCE_SCHEMA, "model_config": full.model_config,
                                      "vocabulary": full.vocabulary, "step": steps[name], "model": state,
                                      "protocol": full.config["generation"], "lineage": lineage})
        selection["models"][name] = {"step": steps[name], "model_tensor_sha256": lab.model_hash(state),
                                     "file": filename, "file_sha256": p.sha(output / filename)}
    # This write is intentionally before ANY new heldout metric or generation.
    lab.write_json(output / "selection-before-heldout.json", selection)
    selection_sha = p.sha(output / "selection-before-heldout.json")
    models = {name: model_from_weights(full.model_config, state) for name, state in weights.items()}
    new_task = {name: {split: {"assistant_NLL": p.evaluate(model, rows), "generation": generation_suite(model, full.vocabulary, rows)}
                       for split, rows in full.samples.items()} for name, model in models.items()}
    baselines = {split: p.baseline(rows, full.samples["train"], 325) for split, rows in full.samples.items()}
    original = model_from_weights(full.base["model_config"], full.base["model"])
    old_documents = lab.old.read_documents()
    old_samples, old_unknowns = lab.old.make_samples(old_documents, full.base["vocabulary"], 32)
    old_models = {"original_Lab30_step60": original, **models}
    old_probe = {name: {split: lab.old.evaluate(model, rows, 4) for split, rows in old_samples.items()}
                 for name, model in old_models.items()}
    report = {"schema": "lab54-final-comparison-v1", "kind": "actual fixed CPU SFT, two masks with unequal scored-token budgets",
              "config": full.config, "environment": lab.environment(), "selection_file_sha256": selection_sha,
              "selected_steps": steps, "source_identities": {branch: t.identity for branch, t in trainers.items()},
              "new_heldout_evaluated": True, "new_heldout_model_set_fixed_before_scoring": True,
              "parameters": 47296, "base_parameters": 44608, "vocabulary_size": 325,
              "raw_four_parameter_shaped_arrays_bytes_not_peak": 1513472,
              "training_budget": {branch: {"updates": t.step, "input_presentations": sum(h["input_tokens"] for h in t.history),
                                            "scored_target_presentations": sum(h["scored_targets"] for h in t.history)} for branch, t in trainers.items()},
              "coverage": {split: coverage(rows) for split, rows in full.samples.items()},
              "new_task": new_task, "common_assistant_baselines": baselines,
              "old_domain_probe": {"meaning": "24 old Lab30 notes; original train/validation/test names retained only as old-domain probe partitions, never new heldout",
                                   "token_contract": "original283 vocabulary, original UNK mapping and32-input chunks/EOS; expanded models retain full325-class denominator",
                                   "data_sha256": p.sha(lab.old.DATA_PATH), "old_unknown_positions": old_unknowns, "models": old_probe},
              "scope": "One manually grouped authored dataset; gold previous-turn history; raw EM limited by character coverage; no general chat, tool, GPU, or broad-forgetting claim"}
    lab.write_json(output / "report.json", report)
    lab.write_json(output / "sha256.json", {path.name: p.sha(path) for path in sorted(output.iterdir()) if path.is_file()})
    return {"output": str(output), "selected_steps": steps,
            "new_test": {name: {"assistant_NLL": values["test"]["assistant_NLL"]["mean_nll"],
                                "raw_EM_count": values["test"]["generation"]["raw_string_EM_count"],
                                "answer_turns": values["test"]["generation"]["answer_turns"]} for name, values in new_task.items()}}
