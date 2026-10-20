"""Score every fixed CPU checkpoint without filtering or repairing generated IDs."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import time
import torch
from task_v1 import SYSTEM, BOS, EOS, PAD, score_bytes, outcome_counts, paired_retention
from cpu_train_v1 import load_state, plans, new_model, rows, verify_prepared, evaluate, write_json

HERE = Path(__file__).resolve().parent
ROLES = ["cpu-new-validation", "cpu-old-validation", "cpu-new-confirmation", "cpu-old-confirmation", "cpu-old-train"]


def interpret(ids, stop_reason, data):
    normal_end = stop_reason == "eos"
    answer_ids = ids[:-1] if normal_end else ids
    illegal = [i for i in answer_ids if i >= 256 or i < 0]
    raw = None if illegal else bytes(answer_ids)
    text, decode_error = None, None
    if raw is not None:
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as error:
            decode_error = {"start": error.start, "end": error.end, "reason": error.reason}
    if not normal_end:
        score = {"outcome": "not_ended", "correct": False}
    elif illegal:
        score = {"outcome": "format_error", "correct": False, "reason": "output_contains_nonbyte_protocol_id"}
    else:
        score = score_bytes(raw, normal_end, data)
    return {"normal_end": normal_end, "answer_token_ids": answer_ids, "illegal_protocol_ids": illegal,
            "raw_hex": raw.hex() if raw is not None else None, "text": text, "decode_error": decode_error, "score": score}


@torch.no_grad()
def generate_batch(model, examples, max_new_tokens=64):
    old_mode = model.training
    model.eval()
    prefixes = [[BOS, *(SYSTEM+"\n\n"+r["user"]+"\nAnswer:").encode()] for r in examples]
    sequences = [x.copy() for x in prefixes]
    samples = [[] for _ in examples]
    traces = [[] for _ in examples]
    reasons = [None for _ in examples]
    forward_batches = 0
    try:
        for step in range(1, max_new_tokens+1):
            for i in range(len(examples)):
                if reasons[i] is None and len(sequences[i]) > model.context:
                    reasons[i] = "context_limit"
            active = [i for i in range(len(examples)) if reasons[i] is None]
            if not active:
                break
            length = max(len(sequences[i]) for i in active)
            x = torch.full((len(active), length), PAD, dtype=torch.long)
            for j, i in enumerate(active):
                x[j, :len(sequences[i])] = torch.tensor(sequences[i])
            logits = model(x)
            forward_batches += 1
            for j, i in enumerate(active):
                last = logits[j, len(sequences[i])-1]
                if not bool(torch.isfinite(last).all()):
                    raise ValueError("nonfinite generation logits")
                token = int(last.argmax())
                logp = torch.log_softmax(last.double(), dim=-1)[token].item()
                traces[i].append({"step": step, "input_length": len(sequences[i]), "sampled_id": token,
                                  "unrestricted_log_probability": logp})
                samples[i].append(token)
                sequences[i].append(token)
                if token == EOS:
                    reasons[i] = "eos"
                elif step == max_new_tokens:
                    reasons[i] = "step_budget"
    finally:
        model.train(old_mode)
    records = []
    for i, row in enumerate(examples):
        records.append({
            "id": row["id"], "parent_id": row["parent_id"], "task": row["task"], "case": row["case"],
            "split": row["split"], "prompt_ids": prefixes[i], "prompt_bytes_sha256": hashlib.sha256(bytes(prefixes[i][1:])).hexdigest(),
            "sampled_ids": samples[i], "generated_steps": len(samples[i]), "stop_reason": reasons[i],
            "trace": traces[i], **interpret(samples[i], reasons[i], row["input"]),
        })
    return records, forward_batches


def summarize(records):
    groups = {}
    for row in records:
        key = row["case"] if row["task"] == "sum" else row["task"]
        groups.setdefault(key, []).append(row)
    by_category = {key: outcome_counts([r["score"] for r in values]) for key, values in groups.items()}
    combined = outcome_counts([r["score"] for r in records])
    combined["by_category"] = by_category
    combined["parent_groups"] = len({r["parent_id"] for r in records})
    combined["category_macro_accuracy"] = math.fsum(r["accuracy"] for r in by_category.values())/len(by_category)
    if records[0]["task"] == "sum":
        answerable = [r for r in records if r["case"] not in ["missing", "conflict"]]
        insufficient = [r for r in records if r["case"] in ["missing", "conflict"]]
        combined["unnecessary_refusal_rate"] = sum(r["score"]["outcome"] == "unnecessary_refusal" for r in answerable)/len(answerable)
        combined["unsupported_answer_rate"] = sum(r["score"]["outcome"] == "unsupported_answer" for r in insufficient)/len(insufficient)
        combined["answerable_attempts"] = len(answerable)
        combined["insufficient_attempts"] = len(insufficient)
    return combined


def run(runs, output):
    runs, output = Path(runs), Path(output)
    if output.exists():
        raise ValueError("scoring output already exists")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    prepared = verify_prepared(HERE / "results/data-stage-v1/prepared")
    audit = json.loads((runs / "audit-v1/audit.json").read_bytes())
    assert audit["passed"] and all(audit["resume"].values())
    plan, execution = plans()
    names = ["base"] + [f"{m}-{s}" for m in ["full", "lora"] for s in plan["seeds"]]
    selected = []
    for name in names:
        report = json.loads((runs / name / "run.json").read_bytes())
        entry = report["checkpoints"][-1]
        assert entry["step"] == (64 if name == "base" else 12)
        checkpoint = runs / name / entry["path"]
        assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == entry["sha256"]
        selected.append({"name": name, "checkpoint": str(checkpoint.resolve()), "sha256": entry["sha256"],
                         "identity": report["identity"]})
    output.mkdir(parents=True)
    # No confirmation dataset is parsed before the selection identity is saved.
    write_json(output / "selection-before-scoring.json", {
        "schema": "lab122-fixed-cpu-selection-v1", "rule": "base64 and all six final12; no best-seed or best-validation selection",
        "checkpoints": selected, "roles": ROLES, "max_new_tokens": 64,
        "scorer_sha256": hashlib.sha256((HERE / "task_v1.py").read_bytes()).hexdigest(),
        "generation_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "prepared_manifest_sha256": execution["prepared_manifest_sha256"],
        "author_has_seen_data": True, "cpu_engineering_only": True,
    })
    data = {role: rows(prepared, role) for role in ROLES}
    states = {entry["name"]: load_state(entry["checkpoint"], entry["sha256"], entry["identity"]) for entry in selected}
    results, all_records, forward_batches, generated_steps, processed = {}, {}, 0, 0, 0
    start = time.perf_counter()
    try:
        for entry in selected:
            name, state = entry["name"], states[entry["name"]]
            model, _, _ = new_model(entry["identity"], None if name == "base" else states["base"])
            model.load_state_dict(state["model"], strict=True)
            model.eval()
            directory = output / name
            directory.mkdir()
            results[name], all_records[name] = {}, {}
            for role, examples in data.items():
                records = []
                with (directory / (role + ".jsonl")).open("xb") as stream:
                    for offset in range(0, len(examples), 8):
                        part, calls = generate_batch(model, examples[offset:offset+8], 64)
                        forward_batches += calls
                        generated_steps += sum(r["generated_steps"] for r in part)
                        processed += len(part)
                        for row in part:
                            stream.write((json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n").encode())
                        stream.flush()
                        records.extend(part)
                results[name][role] = {"generation": summarize(records), "teacher_forced": evaluate(model, examples)}
                all_records[name][role] = records
                print(json.dumps({"model": name, "role": role, "attempts": len(records),
                                  "correct": sum(r["score"]["correct"] for r in records)}), flush=True)
            write_json(directory / "report.json", results[name])
        retention = {}
        for name in names[1:]:
            retention[name] = {}
            for role in ["cpu-old-validation", "cpu-old-confirmation", "cpu-old-train"]:
                retention[name][role] = {}
                for task in ["lookup", "copy"]:
                    before = {r["id"]: r["score"]["correct"] for r in all_records["base"][role] if r["task"] == task}
                    after = {r["id"]: r["score"]["correct"] for r in all_records[name][role] if r["task"] == task}
                    retention[name][role][task] = paired_retention(before, after)
        assert processed == 1120
        assert all(hashlib.sha256(Path(e["checkpoint"]).read_bytes()).hexdigest() == e["sha256"] for e in selected)
        report = {"passed": True, "attempts": processed, "greedy_generated_steps": generated_steps,
                  "greedy_forward_batches": forward_batches, "teacher_forced_examples": processed,
                  "teacher_forced_forward_batches": sum(math.ceil(len(v)/8) for v in data.values())*len(names),
                  "seconds_including_nll_and_files": time.perf_counter()-start,
                  "results": results, "old_task_retention": retention, "source_checkpoints_unchanged": True,
                  "optimizer_updates": 0, "public_model_execution": False}
        write_json(output / "report.json", report)
        return {"passed": True, "attempts": processed, "steps": generated_steps,
                "seconds": report["seconds_including_nll_and_files"]}
    except Exception as error:
        write_json(output / "failure.json", {"error": repr(error), "completed_attempts": processed,
                  "greedy_forward_batches": forward_batches, "generated_steps": generated_steps,
                  "seconds": time.perf_counter()-start})
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.runs, args.output)))
