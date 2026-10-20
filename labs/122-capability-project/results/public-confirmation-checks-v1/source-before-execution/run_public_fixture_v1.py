"""Small random-Qwen process fixture for the same engine; never a public capability run."""
from pathlib import Path
import argparse
import json
import torch
from transformers import Qwen3Config, Qwen3ForCausalLM
from task_v1 import canonical, reference, score_bytes, require
from public_io_v1 import COMMON_SOURCES, digest_file, contracts, write_json
from public_model_v1 import attach_lora, optimizer_for, architecture_inventory
from public_engine_v1 import Runtime, run_training
from public_evaluate_v1 import evaluate_sets

HERE = Path(__file__).resolve().parent


def tiny():
    torch.manual_seed(1708002)
    config = Qwen3Config(vocab_size=128, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=64,
        tie_word_embeddings=True, pad_token_id=127, eos_token_id=2, attention_dropout=0.0, use_cache=False)
    config._attn_implementation = "eager"
    return Qwen3ForCausalLM(config).float()


def encoded(name, problem, task, case, prefix, split):
    answer = canonical(reference(problem))
    target = list(answer.encode("ascii"))+[2]
    full = prefix+target
    return {"id": name, "parent_id": name, "task": task, "case": case, "split": split,
        "input": problem, "answer": answer, "prompt_ids": prefix,
        "input_ids": full[:-1], "labels": [-100]*(len(prefix)-1)+target,
        "content_targets": len(target)-1, "target_tokens": len(target)}


def fixtures():
    training = [encoded(f"fixture-copy-{i}", {"operation": "COPY", "records": [], "query": [],
        "copy_value": i+1}, "copy", "complete", list(f"C{i+1}:".encode()), "train") for i in range(32)]
    new = []
    for i, case in enumerate(["complete", "missing", "conflict", "same_duplicate", "irrelevant_conflict"]):
        records = [["a", 1], ["b", 2], ["c", 3]]
        if case == "missing":
            records.pop(1)
        if case == "conflict":
            records.append(["b", 4])
        if case == "same_duplicate":
            records.append(["b", 2])
        if case == "irrelevant_conflict":
            records.append(["c", 4])
        new.append(encoded("fixture-"+case, {"operation": "SUM", "records": records,
            "query": ["a", "b"], "copy_value": None}, "sum", case, [84, 48+i, 58], "validation"))
    old = [
        encoded("fixture-lookup", {"operation": "LOOKUP", "records": [["a", 1]],
            "query": ["a"], "copy_value": None}, "lookup", "complete", [84, 53, 58], "validation"),
        encoded("fixture-copy", {"operation": "COPY", "records": [], "query": [],
            "copy_value": 2}, "copy", "complete", [84, 54, 58], "validation")]
    require(all(len(r["input_ids"]) <= 64 for r in training+new+old), "tiny context")
    return training, {"new-validation": new, "old-validation": old}


class TinyBytes:
    def score(self, ids, stopped, problem):
        require(all(type(i) is int and 0 <= i < 128 for i in ids), "fixture output ID")
        if stopped:
            require(ids and ids[-1] == 2 and 2 not in ids[:-1], "fixture EOS")
        raw = bytes(ids[:-1] if stopped else ids)
        return {"raw_hex": raw.hex(), "raw_text": raw.decode("ascii"), "invalid_ids": [],
                "score": score_bytes(raw, stopped, problem)}


def build(method):
    model = tiny()
    if method == "lora":
        attach_lora(model, 17081)
    return model


def run(args):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    config = json.loads((HERE/"public-fixture-contract-v1.json").read_bytes())
    training, development = fixtures()
    model = build(args.method)
    plan, _ = contracts()
    rate = config["learning_rates"][args.method]
    trial = {"schema": "lab122-fixture-trial-v1",
        "cohort": {"purpose": "public-engine-fixture-v1", "world_size": 1,
            "sources": {n: digest_file(HERE/n) for n in COMMON_SOURCES+
                ["run_public_fixture_v1.py", "public-fixture-contract-v1.json"]}},
        "method": args.method, "seed": config["training_seed"], "learning_rate": rate,
        "planned_steps": 3, "observe_steps": config["observe_steps"], "train_rows": len(training),
        "optimizer": plan["optimizer"], "model_inventory": architecture_inventory(model)}
    optimizer = optimizer_for(model, rate, plan["optimizer"])
    frozen = {n: p.detach().clone() for n, p in model.named_parameters() if not p.requires_grad}
    def evaluate(plain, step, destination):
        return evaluate_sets(plain, development, TinyBytes(), "cpu", destination,
            {"identity": trial, "step": step, "purpose": "mechanism fixture"},
            maximum=4, eos_id=2, pad_id=127, context=64)
    result = run_training(model, optimizer, training, trial, Runtime(), args.output, evaluate,
                          args.until, args.resume, args.resume_sha, pad_id=127)
    require(all(torch.equal(p, frozen[n]) for n, p in model.named_parameters() if n in frozen),
            "frozen base changed")
    write_json(Path(args.output)/"fixture-scope.json", {"purpose": "public-engine-fixture-v1",
        "frozen_parameter_tensors_checked": len(frozen), "frozen_base_unchanged": True,
        "parameters": architecture_inventory(model), "optimizer_updates": result["actual_updates"],
        "public_study": False, "pretrained_weights": False})
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=["full", "lora"], required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--until", type=int)
    parser.add_argument("--resume")
    parser.add_argument("--resume-sha")
    run(parser.parse_args())
