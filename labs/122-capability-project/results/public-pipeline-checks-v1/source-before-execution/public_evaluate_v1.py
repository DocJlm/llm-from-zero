"""Strict per-row generation and teacher-forced metrics, usable without DDP wrappers."""
from pathlib import Path
import math
import torch
from torch.nn import functional as F
from task_v1 import require, outcome_counts
from public_steps_v1 import collate
from public_io_v1 import write_json, append_json, identity


def autocast(device):
    return torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=str(device).startswith("cuda"))


@torch.no_grad()
def teacher_row(model, row, device, eos_id=151645, pad_id=151643):
    x, attention, labels, _ = collate([row], device, pad_id)
    with autocast(device):
        logits = model(input_ids=x, attention_mask=attention, use_cache=False).logits
    selected = labels[0] != -100
    scores = logits[0][selected].double()
    targets = labels[0][selected]
    require(bool(torch.isfinite(scores).all()), "nonfinite evaluation logits")
    nll = -F.log_softmax(scores, -1).gather(-1, targets[:, None])[:, 0]
    end = targets == eos_id
    require(int(end.sum()) == 1 and int(targets[-1]) == eos_id, "one final EOS target")
    return {"content_nll_sum": nll[~end].sum().item(), "content_targets": int((~end).sum()),
            "eos_nll_sum": nll[end].sum().item(), "eos_targets": 1}


@torch.no_grad()
def greedy_row(model, row, decoder, device, maximum=64, eos_id=151645, context=1024):
    prefix = row["prompt_ids"].copy()
    ids, trace, reason = [], [], None
    for step in range(1, maximum+1):
        current = prefix+ids
        if len(current) > context:
            reason = "context_limit"
            break
        x = torch.tensor([current], dtype=torch.long, device=device)
        with autocast(device):
            last = model(input_ids=x, attention_mask=torch.ones_like(x), use_cache=False,
                         logits_to_keep=1).logits[0, -1]
        require(bool(torch.isfinite(last).all()), "nonfinite greedy logits")
        token = int(last.argmax())
        trace.append({"step": step, "input_length": len(current), "sampled_id": token,
                      "unrestricted_log_probability": torch.log_softmax(last.double(), -1)[token].item()})
        ids.append(token)
        if token == eos_id:
            reason = "eos"
            break
    if reason is None:
        reason = "step_budget"
    decoded = decoder.score(ids, reason == "eos", row["input"])
    return {"sampled_ids": ids, "trace": trace, "stop_reason": reason, **decoded}


def summarize(records):
    require(records, "nonempty evaluation")
    totals = outcome_counts([r["score"] for r in records])
    classes = {}
    for row in records:
        key = row["case"] if row["task"] == "sum" else row["task"]
        classes.setdefault(key, []).append(row)
    totals["by_category"] = {key: outcome_counts([r["score"] for r in rows]) for key, rows in classes.items()}
    totals["macro_accuracy"] = math.fsum(x["accuracy"] for x in totals["by_category"].values())/len(classes)
    content = math.fsum(r["teacher_forced"]["content_nll_sum"] for r in records)
    ncontent = sum(r["teacher_forced"]["content_targets"] for r in records)
    ending = math.fsum(r["teacher_forced"]["eos_nll_sum"] for r in records)
    totals.update(content_nll_sum=content, content_targets=ncontent, content_mean_nll=content/ncontent,
                  eos_nll_sum=ending, eos_targets=len(records), eos_mean_nll=ending/len(records),
                  parent_groups=len({r["parent_id"] for r in records}))
    if records[0]["task"] == "sum":
        answered = [r for r in records if r["case"] in ["complete", "same_duplicate", "irrelevant_conflict"]]
        insufficient = [r for r in records if r["case"] in ["missing", "conflict"]]
        require(answered and insufficient, "both evidence roles required")
        totals.update(
            unnecessary_refusal_rate=sum(r["score"]["outcome"] == "unnecessary_refusal" for r in answered)/len(answered),
            unsupported_answer_rate=sum(r["score"]["outcome"] == "unsupported_answer" for r in insufficient)/len(insufficient),
            answerable_attempts=len(answered), insufficient_attempts=len(insufficient))
    return totals


def evaluate_sets(model, datasets, decoder, device, output, binding, maximum=64,
                  eos_id=151645, pad_id=151643, context=1024):
    output = Path(output)
    require(not output.exists(), "evaluation output already exists")
    output.mkdir(parents=True)
    write_json(output/"binding-before-evaluation.json", binding)
    old_mode = model.training
    model.eval()
    summaries, files, attempts, steps = {}, [], 0, 0
    try:
        for role, rows in datasets.items():
            records = []
            for row in rows:
                record = {k: row[k] for k in ["id", "parent_id", "task", "case", "split"]}
                record["teacher_forced"] = teacher_row(model, row, device, eos_id, pad_id)
                record.update(greedy_row(model, row, decoder, device, maximum, eos_id, context))
                append_json(output/(role+".jsonl"), record)
                records.append(record); attempts += 1; steps += len(record["sampled_ids"])
            summaries[role] = summarize(records)
            files.append(identity(output/(role+".jsonl")))
    finally:
        model.train(old_mode)
    result = {"schema": "lab122-public-evaluation-v1", "binding": binding, "roles": summaries,
              "attempts": attempts, "greedy_steps": steps, "teacher_forced_rows": attempts,
              "records": files, "all_outputs_kept": True}
    write_json(output/"report.json", result)
    return {"step": binding["step"], "report": identity(output/"report.json"), "roles": summaries,
            "attempts": attempts, "greedy_steps": steps}
