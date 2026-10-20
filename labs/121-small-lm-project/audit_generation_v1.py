"""Independently reconstruct byte files, cropped inputs and sampling decisions."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import unicodedata
import torch
from model_v1 import Decoder


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def audit(results, checkpoints, output):
    output = Path(output)
    assert not output.exists()
    torch.set_num_threads(1)
    findings = []
    for condition in ["retain", "dedup"]:
        folder = Path(results)/condition
        report = json.loads((folder/"generation.json").read_bytes())
        plan_raw = (folder/"plan.json").read_bytes()
        plan = json.loads(plan_raw)
        checkpoint = Path(checkpoints[condition])
        assert sha(checkpoint.read_bytes()) == report["checkpoint_sha256"]
        assert sha(plan_raw) == report["plan_sha256"]
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        assert report["checkpoint_identity"] == state["identity"]
        model = Decoder(state["identity"]["profile"])
        model.load_state_dict(state["model"])
        model.eval()
        assert {p["id"] for p in plan["prompts"]} == {s["id"] for s in report["samples"]}
        for prompt in plan["prompts"]:
            sample = json.loads((folder/(prompt["id"]+".json")).read_bytes())
            raw = (folder/(prompt["id"]+".bin")).read_bytes()
            normalized = unicodedata.normalize("NFC", prompt["text"].replace("\r\n", "\n").replace("\r", "\n")).strip("\n")
            history = [256, *normalized.encode("utf-8")]
            generator = torch.Generator().manual_seed(prompt["sampling_seed"])
            assert sample["original_prompt"] == prompt["text"] and sample["normalized_prompt"] == normalized
            assert sample["sampling_seed"] == prompt["sampling_seed"]
            assert sample["temperature"] == plan["temperature"] and sample["max_new_tokens"] == plan["max_new_tokens"]
            assert sample["model_context"] == model.context
            assert len(sample["trace"]) == len(sample["sampled_ids"]) <= plan["max_new_tokens"]
            for step, row in enumerate(sample["trace"], 1):
                crop = history[-model.context:]
                assert row["step"] == step and row["input_ids"] == crop
                assert row["dropped_history_tokens"] == len(history)-len(crop)
                with torch.no_grad():
                    logits = model(torch.tensor([crop]))[0, -1].double().tolist()
                if step == 1:
                    assert logits == row["first_step_unrestricted_logits"]
                scaled = [value/plan["temperature"] for value in logits]
                maximum = max(scaled[i] for i in range(259) if i not in [256, 258])
                weights = [0. if i in [256, 258] else math.exp(value-maximum) for i, value in enumerate(scaled)]
                total = math.fsum(weights)
                probabilities = torch.tensor([value/total for value in weights], dtype=torch.float64)
                sampled = int(torch.multinomial(probabilities, 1, generator=generator).item())
                assert sampled == row["sampled_id"] == sample["sampled_ids"][step-1]
                assert math.isclose(row["sampling_probability"], probabilities[sampled].item(), rel_tol=1e-12, abs_tol=1e-15)
                max_raw = max(logits)
                unrestricted = math.exp(logits[sampled]-max_raw)/math.fsum(math.exp(x-max_raw) for x in logits)
                assert math.isclose(row["unrestricted_model_probability"], unrestricted, rel_tol=1e-12, abs_tol=1e-15)
                assert sampled < 256 or sampled == 257
                history.append(sampled)
                if sampled == 257:
                    assert step == len(sample["trace"])
            ids = sample["sampled_ids"]
            assert raw == bytes(token for token in ids if token < 256)
            assert raw.hex() == sample["raw_hex"] and sha(raw) == sample["raw_sha256"]
            assert len(raw) == sample["generated_byte_count"]
            assert sample["stop_reason"] == ("eos" if ids[-1] == 257 else "step_budget")
            if ids[-1] != 257:
                assert len(ids) == plan["max_new_tokens"]
            try:
                decoded = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as error:
                assert sample["utf8"]["valid_utf8"] is False and sample["utf8"]["strict_text"] is None
                assert sample["utf8"]["replacement_preview"] == raw.decode("utf-8", errors="replace")
                assert sample["utf8"]["decode_error"] == {"start": error.start, "end": error.end, "reason": error.reason}
            else:
                assert sample["utf8"]["valid_utf8"] is True and sample["utf8"]["strict_text"] == decoded
            findings.append({"condition": condition, "id": prompt["id"], "steps": len(ids),
                             "bytes": len(raw), "valid_utf8": sample["utf8"]["valid_utf8"],
                             "stop_reason": sample["stop_reason"], "all_contexts_and_draws_replayed": True})
    report = {"passed": True, "scope": "independent normalization, byte/UTF8 checks, crop reconstruction, scalar probability calculation and sampling replay; same decoder implementation",
              "samples": findings, "model_optimized": False, "scientific_effect_claim": False}
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--retain-checkpoint", type=Path, required=True)
    p.add_argument("--dedup-checkpoint", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(audit(args.results, {"retain": args.retain_checkpoint, "dedup": args.dedup_checkpoint}, args.output)))
