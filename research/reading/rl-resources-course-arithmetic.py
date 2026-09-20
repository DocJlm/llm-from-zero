"""One standard-library arithmetic pass for the declared 1111 teaching examples."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json

HERE = Path(__file__).resolve().parent
OUT = HERE / "rl-resources-course-arithmetic-corrected.json"
if OUT.exists():
    raise FileExistsError("Preserve the existing arithmetic record")


def units(n):
    return {"bytes": n, "GiB": n / 2**30, "MiB": n / 2**20, "KiB": n / 2**10}


result = {"status": "started", "models": 0, "training": 0, "sampling": 0,
          "scope": "Original conditional arithmetic; no performance measurement",
          "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
try:
    prompts = [12, 16, 8, 20, 10, 14, 18, 6]
    lengths = [[4, 8, 12, 16], [6, 6, 10, 18], [2, 4, 6, 8], [8, 12, 16, 20],
               [3, 5, 7, 9], [10, 10, 10, 10], [12, 14, 16, 18], [1, 3, 5, 7]]
    rows = [(p, r) for p, group in zip(prompts, lengths) for r in group]
    real = sum(r for p, r in rows)
    prompt_work = sum(p for p, r in rows)
    full = sum(p + r for p, r in rows)
    inputs = sum(p + r - 1 for p, r in rows)
    padded_response = len(rows) * max(r for p, r in rows)
    padded_inputs = len(rows) * max(p + r - 1 for p, r in rows)
    result["length_totals_before_check"] = [len(rows), real, prompt_work, full, inputs, padded_response, padded_inputs]
    if (len(rows), real, prompt_work, full, inputs, padded_response, padded_inputs) != (32, 296, 416, 712, 680, 640, 1248):
        raise ValueError("Length ledger differs from hand totals")
    result["tokens"] = {"prompts": prompts, "response_lengths": lengths, "candidates": len(rows),
        "real_response": real, "average_response": real / len(rows), "prompt_presentations": prompt_work,
        "full_sequence_positions": full, "forward_input_positions": inputs,
        "response_padding": {"capacity": padded_response, "waste": padded_response-real, "fraction": str(Fraction(padded_response-real,padded_response))},
        "input_padding": {"capacity": padded_inputs, "waste": padded_inputs-inputs, "fraction": str(Fraction(padded_inputs-inputs,padded_inputs))},
        "two_update_passes": 2*inputs, "two_loss_presentations": 2*real,
        "microbatches_size4_per_pass": len(rows)//4}
    shapes = {"token_embedding": [(64,32)], "positions": [(64,32)], "output_head": [(32,64)],
              "two_blocks": [(32,96),(32,32),(32,128),(128,32),(32,),(32,),(32,),(32,)]*2,
              "final_norm": [(32,),(32,)]}
    counts = {}
    for name, tensors in shapes.items():
        total = 0
        for shape in tensors:
            numel = 1
            for dimension in shape: numel *= dimension
            total += numel
        counts[name] = total
    p = sum(counts.values())
    if p != 31040: raise ValueError("CPU shape total differs")
    kv = 2*2*8*40*4*8*4
    result["cpu"] = {"shape_groups": counts, "parameters": p, "weights": units(4*p),
        "actor_states": units(16*p), "actor_plus_reference": units(20*p),
        "actor_reference_rollout": units(24*p), "kv_dynamic_40": units(kv),
        "kv_static_64": units(2*2*8*64*4*8*4),
        "conditional_resident_subtotal_with_kv": units(24*p+kv),
        "one_hidden_microbatch_tensor": units(4*39*32*4)}
    selected = padded_response*(8+4+4+1)+32*(4+4)
    full_vocab = padded_response*64000*4
    if (selected,full_vocab)!=(11136,163840000): raise ValueError("Rollout storage differs")
    result["records"] = {"selected_action_ledger": units(selected), "one_full_vocab_fp32": units(full_vocab)}
    kv1 = 2*24*8*2048*4*128*2
    kv7 = 2*32*8*2048*8*128*2
    result["single_device"] = {
        "one_b_actor": units(16*10**9), "seven_b_actor": units(16*7*10**9),
        "one_b_reference": units(2*10**9), "one_b_rollout": units(2*10**9),
        "one_b_kv_8": units(kv1), "one_b_kv_32": units(kv1*4),
        "one_b_all_named_resident": units(20*10**9+kv1),
        "hypothetical_24GiB_remainder": units(24*2**30-(20*10**9+kv1)),
        "seven_b_lora_actor": units(2*7*10**9+16*10**7),
        "seven_b_lora_plus_full_ref": units(4*7*10**9+16*10**7),
        "seven_b_lora_plus_frozen_adapter_ref": units(2*7*10**9+20*10**7),
        "seven_b_kv_8": units(kv7)}
    if kv1 != 3*2**28 or kv7 != 2*2**30: raise ValueError("KV independent power-of-two totals differ")
    fwd = 2*10**9*inputs
    train = 6*10**9*inputs*2
    result["dense_matmul_approximation"] = {"each_forward": fwd, "two_training_passes": train,
        "rollout_old_ref_and_two_training_passes": 3*fwd+train}
    serial = 5*(20+12)
    pipe = 20+12+4*max(20,12)
    result["hypothetical_schedule"] = {"serial_seconds": serial, "pipeline_seconds": pipe,
        "serial_reserved_gpu_seconds": 4*serial, "pipeline_reserved_gpu_seconds": 8*pipe,
        "speed_ratio": str(Fraction(serial,pipe)), "gpu_time_ratio": str(Fraction(8*pipe,4*serial))}
    result["filtered_groups"] = {"attempted_groups":13,"kept_groups":8,"attempted_responses":52,"kept_responses":32,"discarded_responses":20}
    result["status"] = "passed"
except Exception as error:
    result.update(status="failed", error=repr(error))
    raise
finally:
    with OUT.open("x",encoding="utf8",newline="\n") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2);handle.write("\n")
print(json.dumps(result,ensure_ascii=False,indent=2))
