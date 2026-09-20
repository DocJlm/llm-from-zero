"""Bounded CPU checks of the READ historical Llama 2 source; no model weights.

Only the already read generate method is extracted. Its literal CUDA allocation
targets are changed to CPU, and a uniform-logit stand-in supplies no LM ability.
The upstream imports, build/checkpoint loading, and tokenizer are never executed.
Output must not exist. Run with this project's existing torch environment.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional, Tuple

import torch
import torch.nn.functional as F


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[2]
    src = root / ".references/llama-family/repos/llama/7565eb6fee2175b2d4fe2cfb45067a61b35d7f5e/llama/generation.py"
    data = src.read_bytes()
    tree = ast.parse(data.decode("utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Llama")
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "generate")
    original_lines = [fn.lineno, fn.end_lineno]
    changed = []

    class CPUOnly(ast.NodeTransformer):
        def visit_Constant(self, node):
            if node.value == "cuda":
                changed.append(node.lineno)
                return ast.copy_location(ast.Constant(value="cpu"), node)
            return node

    fn = CPUOnly().visit(fn)
    unit = ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[]))
    ns = {"torch": torch, "F": F, "List": List, "Optional": Optional, "Tuple": Tuple}
    exec(compile(unit, str(src), "exec"), ns)

    class UniformModel:
        params = SimpleNamespace(max_batch_size=1, max_seq_len=8)

        @staticmethod
        def forward(tokens, start_pos):
            return torch.zeros((*tokens.shape, 3))

    stand_in = SimpleNamespace(model=UniformModel(), tokenizer=SimpleNamespace(pad_id=-1, eos_id=2))
    tokens, logs = ns["generate"](stand_in, [[1]], 2, temperature=0, logprobs=True)
    expected = -math.log(3)
    # Independent probability oracle: each of three tokens has probability 1/3.
    assert tokens == [[0, 0]]
    assert logs == [[0.0, 0.0]]
    assert abs(expected) > 1

    seq_len, start_pos = 2, 3
    historical_mask = torch.triu(torch.full((1, 1, seq_len, seq_len), -torch.inf), diagonal=start_pos + 1)
    scores = torch.zeros((1, 2, seq_len, start_pos + seq_len))
    mask_error = None
    try:
        scores + historical_mask
    except RuntimeError as exc:
        mask_error = str(exc)
    assert mask_error is not None
    # Actual absolute-position definition is independent of the source mask.
    visible = [[j <= start_pos + i for j in range(start_pos + seq_len)] for i in range(seq_len)]
    assert visible == [[True, True, True, True, False], [True] * 5]

    listed_gpu_hours = 184320 + 368640 + 1720320
    total_gpu_hours = 3311616
    batches = [5561, 17072, 30146, 36206, 49375, 57746, 84388, 95235, 127235, 136729, 136868, 181293, 210881, 249356]
    assert sum(batches) == 1418091
    out = {
        "scope": "historical method with CPU allocation substitutions and an original uniform-logit stand-in; no weights, no training",
        "torch": torch.__version__,
        "source": str(src.relative_to(root)).replace("\\", "/"),
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "method_lines": original_lines,
        "only_source_changes": {"cuda_to_cpu_literal_lines": changed},
        "generated_ids": tokens,
        "reported_logprobs": logs,
        "independent_uniform_logprob": expected,
        "historical_mask_shape": list(historical_mask.shape),
        "score_shape": list(scores.shape),
        "mask_runtime_error": mask_error,
        "independent_visible_positions": visible,
        "current_card_gpu_hours_listed_sum": listed_gpu_hours,
        "current_card_reported_total": total_gpu_hours,
        "difference_matching_report_unreleased_34b": total_gpu_hours - listed_gpu_hours,
        "human_preference_14_batch_sum": sum(batches),
        "math_7b_two_task_mean": (14.6 + 2.5) / 2,
        "math_13b_two_task_mean": (28.7 + 3.9) / 2,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(out, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
