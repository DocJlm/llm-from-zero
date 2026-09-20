"""Static DPO design checks only: no torch import, model, training or future Lab execution."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research/reading/dpo-design-fixture.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    vocab, model = data["vocabulary"], data["model"]
    assert len(vocab) == len(set(vocab)) == model["vocab_size"] == 10
    assert model["width"] % model["heads"] == 0
    assert data["main_update"]["updates"] == 1
    assert data["main_update"]["shuffle"] is False
    rows, labels, counts = [], [], []
    for role in ("chosen", "rejected"):
        for pair in data["pairs"]:
            prompt = data["prompts"][pair["prompt"]]
            response = data["responses"][pair[role]]
            assert prompt[0] == 1 and 0 not in prompt and 2 not in prompt
            assert response[-1] == 2 and response.count(2) == 1
            assert 0 not in response and 1 not in response
            assert all(type(x) is int and 0 <= x < 10 for x in prompt + response)
            row = prompt + response
            assert len(row) <= model["context"]
            pad = model["context"] - len(row)
            rows.append(row + [0] * pad)
            labels.append([-100] * len(prompt) + response + [-100] * pad)
            counts.append(len(response))
    assert rows == data["input_ids"]
    assert labels == data["labels_unshifted"]
    assert counts == data["effective_response_tokens"] == [6,3,3,6,3,3,3,3]
    assert sum(counts) == 30
    assert sum(x != -100 for row in labels for x in row[1:]) == 30
    assert sorted(sum(data["microbatch_pair_indices"], [])) == list(range(4))
    c, h, layers = model["width"], model["hidden"], model["layers"]
    parameters = {"token_embedding": 10*c, "position_embedding": 8*c,
                  "attention_with_bias": layers*(4*c*c+4*c), "ffn_with_bias": layers*(2*c*h+h+c),
                  "block_norms": layers*4*c, "final_norm": 2*c, "untied_head": 10*c}
    assert sum(parameters.values()) == data["checks"]["parameter_coordinates"] == 840
    sources = [
        ("labs/28-transformer-block/decoder.py", "Read whole file again for TinyDecoder, Config, causal-only mask, float64 conversion and parameter layout; do not execute run/main or modify it."),
        ("labs/28-transformer-block/requirements.txt", "Read entire one-package CPU torch requirement; no install."),
        ("research/reading/preference-primary-freeze.json", "Own prior frozen DPO reading package; reuse existing reading identity, no new full-paper read count."),
        ("research/reading/preference-primary-paper.md", "Own complete DPO v3 notes with original-page scope; reused without editing."),
        ("research/reading/preference-primary-code.md", "Own selected official implementation notes with line ranges; reused without editing."),
        ("research/preference-primary-arithmetic.json", "Read Gibbs/scalar update/length mean/microbatch fields and reuse explicitly as previously run independent arithmetic, not the proposed tiny-model result."),
        ("research/reading/reward-intro-design.md", "Read collaborator's current complete 1006 design to avoid repeating BT/reward chapter; content design snapshot only, not a model-runtime dependency or original-paper reading.")]
    identities = []
    for name, scope in sources:
        path = ROOT / name
        identities.append({"path": name, "sha256": sha(path), "bytes": path.stat().st_size,
                           "read_scope": scope, "read_date": "2026-09-20"})
    return {"status": "static_design_checks_only_model_not_run",
            "fixture_sha256": sha(FIXTURE), "model_parameters_by_formula": parameters,
            "total_parameters": 840, "sequence_shape": [8,8], "raw_logits_shape": [8,8,10],
            "valid_response_targets": 30, "outer_pair_denominator": 4, "supervised_logit_rows": 30,
            "ignored_or_final_logit_rows": 34, "planned_full_logit_gradient_coordinates": 640,
            "planned_parameter_fd_coordinates": 840,
            "model_weight_bytes_float64": 6720, "two_models_plus_policy_gradient_bytes": 20160,
            "single_raw_logits_bytes": 5120, "single_attention_score_tensor_bytes": 8192,
            "source_identities": identities,
            "not_yet_checked": ["seed5501 actual weights and diagnostic nonzero margin", "full scalar oracle forward",
                                "840 parameter differences", "one SGD step", "microbatch model equivalence",
                                "reference hash unchanged after real training", "disk one-step restore", "runtime and outputs"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    payload = json.dumps(validate(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
