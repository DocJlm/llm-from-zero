"""Compare frozen Pythia-70M checkpoints on original short texts, using CPU only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(__file__).resolve().parents[2]
MODEL = "EleutherAI/pythia-70m"
# Resolve the step branches once, then keep their immutable commit IDs.
REVISIONS = {
    0: "87c8ac0ba129db9b084502d341c6ca8dec0fa01f",
    3000: "58dcbb5909a770307c4e857ba0d74e2343cbf406",
    143000: "de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852",
}
TOKENIZER_REVISION = REVISIONS[143000]


def shifted_nll(logits: torch.Tensor, ids: torch.Tensor) -> tuple[float, int]:
    """Position t predicts input token t+1; there is no padding in this lab."""
    if ids.ndim != 2 or logits.ndim != 3 or logits.shape[:2] != ids.shape:
        raise ValueError("Expected ids [batch, time] and logits [batch, time, vocabulary].")
    if ids.shape[1] < 2:
        raise ValueError("At least two tokens are needed to score a next-token prediction.")
    targets = ids[:, 1:].contiguous()
    predictions = logits[:, :-1, :].contiguous()
    loss_sum = F.cross_entropy(
        predictions.reshape(-1, predictions.shape[-1]).float(),
        targets.reshape(-1), reduction="sum",
    )
    return float(loss_sum.item()), targets.numel()


def aggregate(rows: list[dict]) -> dict:
    """Weight by scored tokens, not by the number of sentences."""
    count = sum(row["scored_tokens"] for row in rows)
    if count <= 0:
        raise ValueError("No tokens were scored.")
    mean = sum(row["nll_sum"] for row in rows) / count
    return {"scored_tokens": count, "mean_nll": mean,
            "perplexity": math.exp(mean) if mean < 700 else None}


def read_examples(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    examples = json.loads(raw)["examples"]
    seen: set[str] = set()
    if not examples:
        raise ValueError("examples must not be empty")
    for row in examples:
        for key in ["id", "language", "text", "prompt"]:
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Each example needs a non-empty string: {key}")
        if row["id"] in seen:
            raise ValueError(f"Duplicate example id: {row['id']}")
        seen.add(row["id"])
    return examples, hashlib.sha256(raw).hexdigest()


def prepare_examples(tokenizer, examples: list[dict], max_tokens: int) -> list[dict]:
    prepared = []
    for row in examples:
        text_ids = tokenizer(row["text"], add_special_tokens=False, return_tensors="pt")["input_ids"]
        prompt_ids = tokenizer(row["prompt"], add_special_tokens=False, return_tensors="pt")["input_ids"]
        if not 2 <= text_ids.shape[1] <= max_tokens:
            raise ValueError(f"{row['id']}: text has {text_ids.shape[1]} tokens; need 2..{max_tokens}. No silent truncation.")
        if not 1 <= prompt_ids.shape[1] <= max_tokens:
            raise ValueError(f"{row['id']}: prompt has {prompt_ids.shape[1]} tokens; need 1..{max_tokens}.")
        prepared.append({**row, "text_ids": text_ids, "prompt_ids": prompt_ids})
    return prepared


@torch.inference_mode()
def score_checkpoint(model, tokenizer, prepared: list[dict], new_tokens: int) -> list[dict]:
    model.eval()
    rows = []
    for row in prepared:
        ids = row["text_ids"]
        logits = model(input_ids=ids, use_cache=False).logits
        total, count = shifted_nll(logits, ids)
        result = {key: row[key] for key in ["id", "language", "text", "prompt"]}
        result.update(input_token_ids=ids[0].tolist(), scored_tokens=count,
                      nll_sum=total, mean_nll=total / count)
        if new_tokens:
            prompt = row["prompt_ids"]
            generated = model.generate(
                input_ids=prompt, attention_mask=torch.ones_like(prompt),
                max_new_tokens=new_tokens, do_sample=False, num_beams=1,
                use_cache=True, pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )[0, prompt.shape[1]:]
            result["continuation_token_ids"] = generated.tolist()
            result["continuation"] = tokenizer.decode(generated, skip_special_tokens=False)
        rows.append(result)
    return rows


def save_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", nargs="+", type=int, choices=list(REVISIONS), default=list(REVISIONS))
    parser.add_argument("--examples", type=Path, default=Path(__file__).with_name("examples.json"))
    parser.add_argument("--output", type=Path, default=ROOT / "labs/runs/checkpoint-observer.json")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "labs/data/downloads/huggingface")
    parser.add_argument("--max-tokens", type=int, default=128)
    parser.add_argument("--new-tokens", type=int, default=16)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--offline", action="store_true", help="Read already cached files without contacting the Hub.")
    args = parser.parse_args()
    if args.threads < 1 or not 2 <= args.max_tokens <= 512 or not 0 <= args.new_tokens <= 64:
        parser.error("threads >= 1; max-tokens in 2..512; new-tokens in 0..64")
    if len(set(args.steps)) != len(args.steps):
        parser.error("Do not repeat steps.")
    # A fresh report per run prevents silently overwriting earlier comparisons.
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}. Choose a new --output path.")
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True)
    examples, data_sha = read_examples(args.examples)
    hub_options = dict(cache_dir=str(args.cache_dir), local_files_only=args.offline, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=TOKENIZER_REVISION, **hub_options)
    prepared = prepare_examples(tokenizer, examples, args.max_tokens)
    report = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "model": MODEL, "tokenizer_revision": TOKENIZER_REVISION,
        "data_sha256": data_sha, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runtime": {"python": platform.python_version(), "torch": torch.__version__,
                    "transformers": importlib.metadata.version("transformers"), "device": "cpu",
                    "dtype": "float32", "attention": "eager", "threads": args.threads},
        "protocol": {"max_tokens": args.max_tokens, "new_tokens": args.new_tokens,
                     "add_special_tokens": False, "first_token_scored": False,
                     "do_sample": False, "source": "original teaching examples, not a benchmark"},
        "requested_steps": args.steps, "complete": False, "checkpoints": [],
    }
    for step in args.steps:
        print(f"加载 step{step} / {REVISIONS[step]}", flush=True)
        model, loading_info = AutoModelForCausalLM.from_pretrained(
            MODEL, revision=REVISIONS[step], dtype=torch.float32,
            attn_implementation="eager", use_safetensors=True,
            output_loading_info=True, **hub_options,
        )
        if loading_info["missing_keys"] or loading_info["mismatched_keys"] or loading_info["error_msgs"]:
            raise RuntimeError(f"Incomplete checkpoint loading: {loading_info}")
        parameters = sum(p.numel() for p in model.parameters())
        if parameters != 70_426_624 or model.config.vocab_size != 50_304:
            raise RuntimeError("This lab expects the documented Pythia-70M architecture.")
        rows = score_checkpoint(model, tokenizer, prepared, args.new_tokens)
        by_language = {lang: aggregate([r for r in rows if r["language"] == lang])
                       for lang in sorted({r["language"] for r in rows})}
        report["checkpoints"].append({"step": step, "revision": REVISIONS[step],
                                      "parameters": parameters, "loading_info": loading_info,
                                      "examples": rows, "by_language": by_language})
        save_report(args.output, report)
        for lang, scores in by_language.items():
            print(f"  {lang}: {scores['scored_tokens']} targets, NLL={scores['mean_nll']:.6f}", flush=True)
        del model
        gc.collect()
    report["complete"] = True
    save_report(args.output, report)
    print(f"记录已保存：{args.output}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main()
