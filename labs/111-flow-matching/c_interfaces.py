"""Bounded source-interface checks; no pretrained model, image generation or metric network."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import contextlib
import hashlib
import io
import json
import os
import math
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def ident(p):
    p = ROOT / p
    b = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def extract(path, names, namespace):
    p = ROOT / path
    tree = ast.parse(p.read_text(encoding="utf8"))
    selected = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names]
    assert {n.name for n in selected} == set(names)
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(p), "exec"), namespace)


def main():
    output = HERE / "results/c-interfaces-v1.json"
    if output.exists():
        raise FileExistsError("Preserve first results.")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    source = ".references/multimodal-flow/c-sources-v1/sd3-ref/other_impls.py"
    infer = ".references/multimodal-flow/sd3-solvers-v1/sd3-ref/sd3_infer.py"
    ns = {"torch": torch, "math": math}
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "checks": [], "torch": torch.__version__,
              "scope": "selected original wrappers, real local CLIP tokenizer, fake T5 tokenizer and tiny loader fixtures",
              "learned_checkpoint_loaded": False, "toy_torch_parameters_created": True, "generative_model_calls": 0,
              "optimizer_updates": 0, "metric_network_calls": 0, "GPU_used": False, "network_access": False,
              "inputs": [ident(source), ident(infer), ident("labs/111-flow-matching/c_interfaces.py")]}
    def check(name, condition, detail):
        report["checks"].append({"name": name, "passed": bool(condition), "detail": detail})
    try:
        from transformers import CLIPTokenizer
        import transformers
        report["transformers"] = transformers.__version__
        folder = ROOT / ".references/multimodal-flow/c-dependencies-v1/clip-tokenizer"
        tokenizer = CLIPTokenizer.from_pretrained(str(folder), local_files_only=True)
        for name in ("vocab.json", "merges.txt", "special_tokens_map.json", "tokenizer_config.json"):
            report["inputs"].append(ident((folder / name).relative_to(ROOT)))
        extract(source, ["SDTokenizer", "SDXLClipGTokenizer"], ns)
        l, g = ns["SDTokenizer"](tokenizer=tokenizer), ns["SDXLClipGTokenizer"](tokenizer)
        empty_l, empty_g = l.tokenize_with_weights("")[0], g.tokenize_with_weights("")[0]
        check("empty_CLIP_L_G_padding_difference", len(empty_l) == len(empty_g) == 77 and empty_l[0][0] == empty_g[0][0] == 49406 and all(x[0] == 49407 for x in empty_l[1:]) and all(x[0] == 0 for x in empty_g[2:]),
              {"L_first4": empty_l[:4], "G_first4": empty_g[:4], "length": len(empty_l)})
        prompts = ["a photo of a cat", "a red cube to the left of a blue sphere on a white table",
                   "a blue cube to the left of a red sphere on a white table", "three yellow ceramic cups on a wooden shelf",
                   "a small chalkboard with the word HELLO written in white", "a green triangle above a purple circle on plain paper",
                   "a glass bottle behind a white ceramic bowl", "a watercolor painting of a lighthouse beside the sea"]
        rows = [{"id": f"S{i:02}", "text": text, "clip_l_ids": [v[0] for v in l.tokenize_with_weights(text)[0]],
                 "clip_g_ids": [v[0] for v in g.tokenize_with_weights(text)[0]]} for i, text in enumerate(prompts)]
        check("eight_control_prompts_fit_CLIP", all(len(r["clip_l_ids"]) == len(r["clip_g_ids"]) == 77 for r in rows), rows)
        long_ids = [v[0] for v in l.tokenize_with_weights(" ".join(["cat"]*80))[0]]
        mismatch = None
        try:
            torch.zeros(1, len(long_ids), 4) + torch.zeros(77, 4)
        except RuntimeError as exc:
            mismatch = str(exc)
        check("CLIP_overlong_input_is_not_truncated", len(long_ids) == 82 and mismatch is not None,
              {"tokens": len(long_ids), "expected_position_values": 77, "tiny_shape_error": mismatch})
        class FakeT5:
            def __call__(self, text):
                return {"input_ids": ([17]*len(text.split()) if text else [])+[1]}
            def get_vocab(self):
                return {"word": 17, "eos": 1, "pad": 0}
        t5 = ns["SDTokenizer"](tokenizer=FakeT5(), has_start_token=False, pad_with_end=False,
                                pad_to_max_length=False, max_length=99999999, min_length=77)
        lens = [len(t5.tokenize_with_weights(text)[0]) for text in ("", "word", " ".join(["word"]*90))]
        check("T5_wrapper_minimum_is_not_maximum", lens == [77, 77, 91], {"lengths": lens, "actual_T5_tokenizer_executed": False})
        extract(infer, ["load_into"], ns)
        class FakeFile:
            def __init__(self, data): self.data = data
            def keys(self): return self.data.keys()
            def get_tensor(self, key): return self.data[key]
        layer = torch.nn.Linear(2, 2, bias=True)
        old_bias = layer.bias.detach().clone()
        logs = io.StringIO()
        with torch.no_grad(), contextlib.redirect_stdout(logs):
            ns["load_into"](FakeFile({"weight": torch.ones(3, 2), "unexpected": torch.zeros(1)}), layer, "", "cpu", torch.float32)
        check("loader_does_not_establish_complete_shape_safe_load", tuple(layer.weight.shape) == (3, 2) and torch.equal(old_bias, layer.bias) and "Skipping key" in logs.getvalue(),
              {"weight_shape_after_set": list(layer.weight.shape), "bias_missing_retained": torch.equal(old_bias, layer.bias), "captured_log": logs.getvalue(),
               "purpose": "prove C must preflight complete key/shape coverage; no learned weights used"})
        rounds, batch, required = 50000//1024+1, 1024, 50000
        numeric = list(range(rounds))
        lexical = sorted(numeric, key=lambda r: f"statistics_{r}.npz")
        def selected(order):
            return [r*batch+i for r in order for i in range(batch)][:required]
        na, la = selected(numeric), selected(lexical)
        difference = len(set(na)^set(la))
        check("RF_unsorted_glob_can_change_trimmed_sample_set", rounds == 49 and rounds*batch == 50176 and difference == 352,
              {"rounds": rounds, "generated": rounds*batch, "evaluated": required, "extra": rounds*batch-required,
               "set_symmetric_difference_if_numeric_vs_lexical": difference, "actual_filesystem_order_claimed": False})
        blocks = math.ceil(50000/1024)
        floor, plus = divmod(50000, blocks)
        sizes = [floor]*(blocks-plus)+[floor+1]*plus
        check("TFGAN_KID_equalized_blocks_not_1024_chunks", blocks == 49 and len(sizes) == 49 and sum(sizes) == 50000 and sizes.count(1020) == 29 and sizes.count(1021) == 20,
              {"if_both_sets_have_50000": {"blocks": blocks, "1020_sized": sizes.count(1020), "1021_sized": sizes.count(1021)},
               "reference_row_count_currently_unknown": True, "TFGAN_executed": False})
        check("zero_width_or_height_must_be_rejected_before_latents", 1024//8 == 128 and 1025//8 == 128,
              {"reference_floor_division": "1024 and1025 both yield128; C requires positive multiples of16 and requested output shape", "full_VAE_executed": False})
        report["passed"] = all(c["passed"] for c in report["checks"])
    except Exception as exc:
        report["passed"] = False
        report["exception"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")
        print(json.dumps({"passed": report.get("passed"), "checks": len(report["checks"]), "model_results": None}))
    assert report["passed"]


if __name__ == "__main__":
    main()
