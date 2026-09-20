"""Materialize a review fixture only; no model, loss, training or lab execution."""
from pathlib import Path
import hashlib
import json
import random

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "reading"


def save_new(name, payload):
    path = OUT / name
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def tensor_values(shape, r):
    size = 1
    for length in shape:
        size *= length
    return [(((17 * j + 7 * r + 3) % 29) - 14) / 70 for j in range(size)]


shapes = {
    "E": [8, 3], "P": [8, 3], "Wq": [3, 2], "Wk": [3, 2],
    "Wv": [3, 3], "Wo": [3, 3], "Wlm": [3, 5], "b": [5],
}
parameters = {name: {"shape": shape, "values_row_major": tensor_values(shape, r)}
              for r, (name, shape) in enumerate(shapes.items())}
seeds = {"candidate_tokens": 5201, "position_priority": 5202,
         "bernoulli_reveal": 5203, "fixed_count_mc": 5204, "secondary_shape": 5205}
tapes = {}
for key in ("candidate_tokens", "position_priority", "bernoulli_reveal"):
    rng = random.Random(seeds[key])
    tapes[key] = [[[rng.random() for _ in range(8)] for _ in range(2)] for _ in range(4)]

fixture = {
    "status": "design_only_pending_review_not_lab_run",
    "dtype": "float64", "device": "cpu", "shape": {"B": 2, "T": 8, "d": 3, "dk": 2, "dv": 3},
    "vocab": {"A": 0, "B": 1, "C": 2, "D": 3, "EOS": 4, "MASK": 5, "BOS": 6, "PAD": 7},
    "output_ids": [0, 1, 2, 3, 4],
    "training": {
        "clean_ids": [[6, 0, 1, 4, 6, 2, 4, 7], [6, 3, 0, 1, 4, 7, 7, 7]],
        "doc_ids": [[10, 10, 10, 10, 11, 11, 11, -1], [20, 20, 20, 20, 20, -1, -1, -1]],
        "valid": [[True] * 7 + [False], [True] * 5 + [False] * 3],
        "position_ids": [[0, 1, 2, 3, 0, 1, 2, 0], [0, 1, 2, 3, 4, 0, 0, 0]],
        "target_eligible": [[False, False, True, True, False, True, True, False],
                            [False, False, True, True, True, False, False, False]],
        "selected_mask": [[False, False, True, False, False, True, True, False],
                          [False, False, False, True, True, False, False, False]],
        "pretrain_eligible": [[False, True, True, True, False, True, True, False],
                              [False, True, True, True, True, False, False, False]],
        "doc_target_counts": {"10": 2, "11": 2, "20": 3},
        "doc_t": {"10": 0.25, "11": 0.5, "20": 0.75},
        "expected_counts": {"responses": 3, "sft_targets": 7, "actual_masks": 5, "pretrain_targets": 9},
        "delta": [[[0.0] * 3 for _ in range(8)] for _ in range(2)],
    },
    "parameters": parameters,
    "parameter_count": sum(len(p["values_row_major"]) for p in parameters.values()),
    "decoding": {
        "initial_ids": [[6, 5, 5, 5, 5, 5, 5, 5], [6, 0, 5, 5, 5, 4, 7, 7]],
        "doc_ids": [[50] * 8, [60] * 6 + [-1, -1]],
        "valid": [[True] * 8, [True] * 6 + [False, False]],
        "position_ids": [list(range(8)), [0, 1, 2, 3, 4, 5, 0, 0]],
        "mutable": [[False] + [True] * 7, [False, False, True, True, True, False, False, False]],
        "steps": 4, "temperature": 1.0,
        "quotient_remainder_expected": [[2, 2, 2, 1], [1, 1, 1, 0]],
        "dream_floor_expected": [[1, 1, 2, 3], [0, 0, 1, 2]],
        "dream_eps": 0.001, "seeds": seeds, "uniform_tapes": tapes,
        "tie_break": "smaller physical position", "eos_behavior": "finish full canvas then truncate display only",
    },
    "oracle": {
        "independent_tokens": {"AA": "1/4", "AB": "1/4", "BA": "1/4", "BB": "1/4"},
        "dependent_tokens": {"AA": "1/2", "BB": "1/2"},
        "confidence_tokens": {"AA": "3/5", "AB": "1/10", "BA": "1/10", "BB": "1/5"},
        "constant_ce": [0.7, 1.3], "constant_ce_t": 0.25,
        "mask_dependent_ce": "0.4+0.13*(i+1)+0.07*len(S)+0.02*sum(j+1 for j in S)",
        "mask_count_lengths": [1, 2, 3, 4, 5], "fixed_count_mc_samples": 2048,
    },
    "gradient": {"parameter_coordinates": 98, "delta_coordinates": 48,
                 "modes": ["same_position", "previous_in_document"],
                 "reductions": ["fixed_token", "response_mean"],
                 "finite_difference_step": 1e-5, "atol": 2e-7, "rtol": 2e-5,
                 "expected_coordinates_checked": 584},
    "secondary": {"B": 1, "T": 6, "d": 2, "dk": 3, "dv": 2,
                  "clean_ids": [[6, 0, 4, 6, 1, 4]], "doc_ids": [[70, 70, 70, 71, 71, 71]],
                  "target_eligible": [[False, True, True, False, True, True]],
                  "selected_mask": [[False, True, False, False, False, True]],
                  "position_ids": [[0, 1, 2, 0, 1, 2]], "doc_t": {"70": 0.4, "71": 0.6},
                  "seed": 5205},
    "scope": "Frozen review inputs only; none of the proposed numerical checks have run.",
}
assert fixture["parameter_count"] == 98
assert sum(map(sum, fixture["training"]["target_eligible"])) == 7
assert sum(map(sum, fixture["training"]["selected_mask"])) == 5
assert sum(map(sum, fixture["training"]["pretrain_eligible"])) == 9
save_new("diffusion-language-design-fixture.json", fixture)

def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

manifest_path = "research/manifests/diffusion-language-acquisition.json"
manifest = json.loads((ROOT / manifest_path).read_text(encoding="utf-8"))
records = [
    "research/reading/diffusion-language-llada-primary.md",
    "research/reading/diffusion-language-llada-code.md",
    "research/reading/diffusion-language-dream-primary.md",
    "research/reading/diffusion-language-dream-handoff.md",
    "research/reading/diffusion-language-dream-freeze.json",
]
own_pages = []
for name, texts, images in [("llada-v3", [3, 19, 20, 21], [19, 20, 21]),
                            ("dream-v1", [3, 4, 5], [4, 5])]:
    for kind, numbers in [("txt", texts), ("png", images)]:
        for p in numbers:
            item = identity(f".references/diffusion-language/papers/{name}/page-{p:03d}.{kind}")
            item["actual_reading"] = "full page text" if kind == "txt" else "viewed full page image"
            own_pages.append(item)
save_new("diffusion-language-design-sources.json", {
    "status": "design_sources_only", "author": "llama2_appendix",
    "inherited_acquisition": identity(manifest_path),
    "papers": [{"name": p["name"], "version": p["version"], "pages": p["pages"],
                "pdf": {k: p["pdf"][k] for k in ("path", "bytes", "sha256")}} for p in manifest["papers"]],
    "collaborative_records_read_full": [identity(p) for p in records],
    "own_original_page_reading": own_pages,
    "upstream_code_read_this_design_turn": [],
    "limits": "Reading collaborators' records is not the author's full reading of their papers/code. Manifest was structurally selected, not fully read as source content. No upstream execution or lab implementation.",
})
print(json.dumps({"status": "design_materialized_only", "parameters": 98,
                  "sft_targets": 7, "actual_masks": 5, "pretrain_targets": 9,
                  "files": ["diffusion-language-design-fixture.json", "diffusion-language-design-sources.json"]}, ensure_ascii=False))
