"""Recompute every saved score from raw IDs; inspect selected decoding steps independently."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import torch
from audit_cpu_v1 import manual_forward

HERE = Path(__file__).resolve().parent
OUTCOMES = ["not_ended", "encoding_error", "format_error", "unnecessary_refusal",
            "unsupported_answer", "wrong_value", "correct"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strict_pairs(items):
    if len({k for k, _ in items}) != len(items):
        raise ValueError("duplicate JSON key")
    return dict(items)


def reject_number(_):
    raise ValueError("nonfinite")


def finite_number(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("nonfinite")
    return number


def strict_json(text):
    return json.loads(text, object_pairs_hook=strict_pairs, parse_constant=reject_number, parse_float=finite_number)


def classify(ids, stop, expected):
    normal = stop == "eos"
    answer_ids = ids[:-1] if normal else ids
    illegal = [x for x in answer_ids if x >= 256 or x < 0]
    raw = None if illegal else bytes(answer_ids)
    text, error = None, None
    if raw is not None:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            error = {"start": exc.start, "end": exc.end, "reason": exc.reason}
    if not normal:
        outcome = "not_ended"
    elif illegal:
        outcome = "format_error"
    elif text is None:
        outcome = "encoding_error"
    else:
        try:
            if len(raw) > 8192:
                raise ValueError("large")
            answer = strict_json(text)
            if type(answer) is not dict or set(answer) != {"status", "value"}:
                raise ValueError("keys")
            if answer["status"] == "ok" and type(answer["value"]) is int:
                pass
            elif answer["status"] == "insufficient" and answer["value"] is None:
                pass
            else:
                raise ValueError("typed fields")
        except (ValueError, TypeError, RecursionError):
            outcome = "format_error"
        else:
            if answer["status"] == expected["status"]:
                outcome = "correct" if answer["value"] == expected["value"] else "wrong_value"
            else:
                outcome = "unnecessary_refusal" if answer["status"] == "insufficient" else "unsupported_answer"
    return outcome, answer_ids, illegal, raw, text, error


def run(scored, output):
    scored, output = Path(scored), Path(output)
    if output.exists():
        raise ValueError("generation audit output already exists")
    torch.set_num_threads(1)
    prepared = HERE / "results/data-stage-v1/prepared"
    selection = json.loads((scored / "selection-before-scoring.json").read_bytes())
    report = json.loads((scored / "report.json").read_bytes())
    assert report["passed"] and report["attempts"] == 1120
    system = (prepared / "system.txt").read_bytes().decode().rstrip("\n")
    data = {role: {r["id"]: r for r in [json.loads(line) for line in (prepared / (role+".jsonl")).read_bytes().splitlines()]}
            for role in selection["roles"]}
    checkpoints_before = {e["name"]: sha(Path(e["checkpoint"])) for e in selection["checkpoints"]}
    assert all(checkpoints_before[e["name"]] == e["sha256"] for e in selection["checkpoints"])
    all_records, total, steps, forward_batches, numeric = {}, 0, 0, 0, []
    for entry in selection["checkpoints"]:
        name = entry["name"]
        all_records[name] = {}
        for role, truth in data.items():
            records = [json.loads(line) for line in (scored/name/(role+".jsonl")).read_bytes().splitlines()]
            assert len(records) == len(truth) and {r["id"] for r in records} == set(truth)
            counts, categories = {k: 0 for k in OUTCOMES}, {}
            for record in records:
                original = truth[record["id"]]
                assert all(record[k] == original[k] for k in ["parent_id", "task", "case", "split"])
                prefix = [256, *(system+"\n\n"+original["user"]+"\nAnswer:").encode()]
                assert record["prompt_ids"] == prefix
                assert record["prompt_bytes_sha256"] == hashlib.sha256(bytes(prefix[1:])).hexdigest()
                ids, trace = record["sampled_ids"], record["trace"]
                assert len(ids) == len(trace) == record["generated_steps"] <= 64
                assert all(type(i) is int and 0 <= i <= 258 for i in ids)
                assert 257 not in ids[:-1]
                if record["stop_reason"] == "eos":
                    assert ids and ids[-1] == 257
                elif record["stop_reason"] == "step_budget":
                    assert len(ids) == 64 and 257 not in ids
                else:
                    assert record["stop_reason"] == "context_limit" and len(prefix)+len(ids) > 512
                for index, item in enumerate(trace):
                    assert item["step"] == index+1 and item["input_length"] == len(prefix)+index <= 512
                    assert item["sampled_id"] == ids[index]
                    assert math.isfinite(item["unrestricted_log_probability"]) and item["unrestricted_log_probability"] <= 0
                outcome, answer_ids, illegal, raw, text, error = classify(ids, record["stop_reason"], strict_json(original["answer"]))
                assert record["score"]["outcome"] == outcome
                assert record["score"]["correct"] is (outcome == "correct")
                assert record["normal_end"] is (record["stop_reason"] == "eos")
                assert record["answer_token_ids"] == answer_ids and record["illegal_protocol_ids"] == illegal
                assert record["raw_hex"] == (raw.hex() if raw is not None else None)
                assert record["text"] == text and record["decode_error"] == error
                counts[outcome] += 1
                category = original["case"] if original["task"] == "sum" else original["task"]
                categories.setdefault(category, []).append(outcome)
            recorded = report["results"][name][role]["generation"]
            assert recorded["attempts"] == len(records) and recorded["counts"] == counts
            assert recorded["accuracy"] == counts["correct"]/len(records)
            assert recorded["parent_groups"] == len({r["parent_id"] for r in records})
            macro = math.fsum(v.count("correct")/len(v) for v in categories.values())/len(categories)
            assert recorded["category_macro_accuracy"] == macro
            for cat, values in categories.items():
                assert recorded["by_category"][cat]["counts"] == {k: values.count(k) for k in OUTCOMES}
            if role.startswith("cpu-new"):
                answerable = [r for r in records if r["case"] in ["complete", "same_duplicate", "irrelevant_conflict"]]
                insufficient = [r for r in records if r["case"] in ["missing", "conflict"]]
                assert recorded["unnecessary_refusal_rate"] == sum(r["score"]["outcome"] == "unnecessary_refusal" for r in answerable)/len(answerable)
                assert recorded["unsupported_answer_rate"] == sum(r["score"]["outcome"] == "unsupported_answer" for r in insufficient)/len(insufficient)
            nll = report["results"][name][role]["teacher_forced"]
            assert {r["id"] for r in nll["examples"]} == set(truth)
            assert nll["content_targets"] == sum(len(r["answer"].encode()) for r in truth.values())
            assert nll["eos_targets"] == len(records)
            assert nll["content_nll_sum"] == math.fsum(r["content_nll_sum"] for r in nll["examples"])
            assert nll["eos_nll_sum"] == math.fsum(r["eos_nll_sum"] for r in nll["examples"])
            all_records[name][role] = records
            total += len(records)
            steps += sum(len(r["sampled_ids"]) for r in records)
            forward_batches += sum(max(len(r["trace"]) for r in records[i:i+8]) for i in range(0, len(records), 8))
        # 42 selected steps: first, second and last step of two records in each model.
        state = torch.load(entry["checkpoint"], map_location="cpu", weights_only=True)
        chosen = [all_records[name]["cpu-new-validation"][0], all_records[name]["cpu-old-confirmation"][0]]
        for record in chosen:
            for index in sorted({0, 1, len(record["trace"])-1}):
                if index >= len(record["trace"]):
                    continue
                ids = record["prompt_ids"] + record["sampled_ids"][:index]
                scores = manual_forward(state, ids)[-1]
                best = int(scores.argmax())
                actual = record["sampled_ids"][index]
                assert best == actual, (name, record["id"], index, best, actual)
                numbers = scores.tolist(); top = max(numbers)
                logp = numbers[actual] - top - math.log(math.fsum(math.exp(v-top) for v in numbers))
                error = abs(logp-record["trace"][index]["unrestricted_log_probability"])
                assert error <= 2e-5, (name, record["id"], index, error)
                numeric.append({"run": name, "row_id": record["id"], "step": index+1,
                                "argmax_equal": True, "log_probability_error": error})
    for name, roles in report["old_task_retention"].items():
        for role, tasks in roles.items():
            for task, actual in tasks.items():
                old = {r["id"]: r["score"]["correct"] for r in all_records["base"][role] if r["task"] == task}
                new = {r["id"]: r["score"]["correct"] for r in all_records[name][role] if r["task"] == task}
                kept = sum(old[k] and new[k] for k in old)
                lost = sum(old[k] and not new[k] for k in old)
                gained = sum(not old[k] and new[k] for k in old)
                neither = len(old)-kept-lost-gained
                assert [actual[k] for k in ["kept", "lost", "gained", "neither"]] == [kept, lost, gained, neither]
                assert actual["retained_among_base_correct"] == (kept/(kept+lost) if kept+lost else None)
                assert actual["accuracy_delta"] == (gained-lost)/len(old)
    assert total == 1120 and steps == report["greedy_generated_steps"]
    assert forward_batches == report["greedy_forward_batches"]
    assert checkpoints_before == {e["name"]: sha(Path(e["checkpoint"])) for e in selection["checkpoints"]}
    result = {"passed": True, "attempts_independently_rescored": total,
              "steps_structurally_reconstructed": steps, "greedy_forward_batches": forward_batches,
              "selected_steps_with_independent_decoder": numeric,
              "max_log_probability_error": max(r["log_probability_error"] for r in numeric),
              "source_checkpoints_unchanged": True, "new_optimizer_updates": 0,
              "scope": "all raw IDs/UTF8/scores/counts/retention; selected 42 greedy steps via existing independent float64 decoder; not full generation rerun"}
    with output.open("xb") as f:
        f.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    return {k: v for k, v in result.items() if k != "selected_steps_with_independent_decoder"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scored", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.scored, args.output)))
