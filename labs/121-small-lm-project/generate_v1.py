"""Generate and preserve complete byte-level samples from an original CPU checkpoint."""
from pathlib import Path
import argparse
import json
import math
import re
import torch
from model_v1 import Decoder
from prepare_v1 import load, need, normalize
from train_v1 import HERE, sha, write_json, configure, checkpoint_load


def validate_plan(path):
    raw = Path(path).read_bytes()
    plan = load(raw)
    need(plan["schema"] == "small-lm-generation-plan-v1", "generation plan schema")
    need(type(plan["temperature"]) in [float, int] and math.isfinite(plan["temperature"]) and plan["temperature"] > 0, "positive finite temperature")
    need(type(plan["max_new_tokens"]) is int and 1 <= plan["max_new_tokens"] <= 4096, "generation step bound")
    need(type(plan["prompts"]) is list and plan["prompts"], "nonempty prompt list")
    ids = set()
    for prompt in plan["prompts"]:
        need(type(prompt["id"]) is str and re.fullmatch("[a-z][a-z0-9-]{0,39}", prompt["id"]) is not None, "prompt ID")
        need(prompt["id"] not in ids, "duplicate prompt ID")
        ids.add(prompt["id"])
        need(type(prompt["text"]) is str, "prompt text")
        normalize(prompt["text"]).encode("utf-8", errors="strict")
        need(type(prompt["sampling_seed"]) is int and 0 <= prompt["sampling_seed"] < 2**63, "sampling seed")
    return plan, raw


def utf8_view(raw):
    try:
        return {"valid_utf8": True, "strict_text": raw.decode("utf-8", errors="strict"),
                "replacement_preview": None, "decode_error": None}
    except UnicodeDecodeError as error:
        return {"valid_utf8": False, "strict_text": None, "replacement_preview": raw.decode("utf-8", errors="replace"),
                "decode_error": {"start": error.start, "end": error.end, "reason": error.reason}}


@torch.no_grad()
def sample_one(model, prompt, temperature, maximum):
    need(type(maximum) is int and 1 <= maximum <= 4096, "generation step bound")
    need(type(temperature) in [float, int] and math.isfinite(temperature) and temperature > 0, "positive finite temperature")
    text = normalize(prompt["text"])
    history = [256, *text.encode("utf-8")]
    generator = torch.Generator(device="cpu").manual_seed(prompt["sampling_seed"])
    sampled, trace = [], []
    was_training = model.training
    model.eval()
    try:
        for step in range(1, maximum+1):
            input_ids = history[-model.context:]
            raw_logits = model(torch.tensor([input_ids], dtype=torch.long))[0, -1].double()
            need(raw_logits.shape == (259,) and bool(torch.isfinite(raw_logits).all()), "finite 259-class logits required")
            scaled = raw_logits/temperature
            need(bool(torch.isfinite(scaled).all()), "temperature scaling overflow")
            scaled[[256, 258]] = float("-inf")
            sampling_probabilities = scaled.softmax(dim=-1)
            token = int(torch.multinomial(sampling_probabilities, 1, generator=generator).item())
            need(token < 256 or token == 257, "forbidden generated token")
            entry = {"step": step, "input_ids": input_ids.copy(),
                     "dropped_history_tokens": len(history)-len(input_ids), "sampled_id": token,
                     "sampling_probability": sampling_probabilities[token].item(),
                     "unrestricted_model_probability": raw_logits.softmax(dim=-1)[token].item()}
            if step == 1:
                entry["first_step_unrestricted_logits"] = raw_logits.tolist()
            trace.append(entry)
            sampled.append(token)
            history.append(token)
            if token == 257:
                break
    finally:
        model.train(was_training)
    byte_ids = [token for token in sampled if token < 256]
    raw = bytes(byte_ids)
    result = {"id": prompt["id"], "original_prompt": prompt["text"], "normalized_prompt": text,
              "prompt_bytes": len(text.encode("utf-8")), "sampling_seed": prompt["sampling_seed"],
              "temperature": temperature, "max_new_tokens": maximum, "model_context": model.context,
              "sampled_ids": sampled, "generated_byte_count": len(raw), "raw_hex": raw.hex(),
              "raw_sha256": sha(raw), "stop_reason": "eos" if sampled[-1] == 257 else "step_budget",
              "utf8": utf8_view(raw), "trace": trace,
              "scope": "byte-level engineering sample; no fluency or scientific effect claim"}
    return result, raw


def generate(checkpoint, expected_sha, plan_path, output):
    checkpoint, output = Path(checkpoint), Path(output)
    need(not output.exists(), "generation output already exists")
    plan, plan_bytes = validate_plan(plan_path)
    need(sha(checkpoint.read_bytes()) == expected_sha, "checkpoint identity mismatch")
    preliminary = torch.load(checkpoint, map_location="cpu", weights_only=True)
    need(preliminary.get("schema") == "small-lm-full-state-v1", "original CPU full checkpoint required")
    saved_identity = preliminary["identity"]
    expected_identity = configure(saved_identity["prepared_manifest_sha256"], saved_identity["profile_name"],
                                  saved_identity["condition"], saved_identity["seed"])
    state = checkpoint_load(checkpoint, expected_sha, expected_identity)
    need(state["completed_updates"] == saved_identity["profile"]["updates"], "use the fixed final-budget checkpoint")
    need(saved_identity["condition"] in plan["conditions"], "condition absent from generation plan")
    torch.set_num_threads(saved_identity["threads"])
    torch.use_deterministic_algorithms(True)
    model = Decoder(saved_identity["profile"])
    model.load_state_dict(state["model"], strict=True)
    output.mkdir(parents=True, exist_ok=False)
    with (output/"plan.json").open("xb") as f:
        f.write(plan_bytes)
    summaries = []
    for prompt in plan["prompts"]:
        sample, raw = sample_one(model, prompt, plan["temperature"], plan["max_new_tokens"])
        with (output/(prompt["id"]+".bin")).open("xb") as f:
            f.write(raw)
        write_json(output/(prompt["id"]+".json"), sample)
        summaries.append({k: sample[k] for k in ["id", "generated_byte_count", "stop_reason", "raw_sha256", "utf8"]})
    report = {"schema": "small-lm-generation-run-v1", "checkpoint_sha256": expected_sha,
              "checkpoint_identity": saved_identity, "completed_updates": state["completed_updates"],
              "plan_sha256": sha(plan_bytes), "sources": {name: sha((HERE/name).read_bytes())
                 for name in ["generate_v1.py", "model_v1.py", "train_v1.py", "prepare_v1.py"]},
              "samples": summaries, "all_planned_prompts_saved": len(summaries) == len(plan["prompts"]),
              "model_optimized": False, "GPU_used": False, "scientific_effect_claim": False}
    write_json(output/"generation.json", report)
    need(sha(checkpoint.read_bytes()) == expected_sha, "checkpoint changed during generation")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--expected-sha256", required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    r = generate(a.checkpoint, a.expected_sha256, a.plan, a.output)
    print(json.dumps({"samples": len(r["samples"]), "all_saved": r["all_planned_prompts_saved"], "model_optimized": False}))


if __name__ == "__main__":
    main()
