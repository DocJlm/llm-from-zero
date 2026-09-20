"""Independent review of Lab47: metadata shapes and new small numeric examples.

No model weights are loaded. Six Transformers models exist on the meta device only.
All written artifacts stay under the explicitly supplied fresh review directory.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/47-olmo-training"
sys.path.insert(0, str(LAB))

import torch
import transformers
from transformers import Olmo2Config, Olmo2ForCausalLM, Olmo3Config, Olmo3ForCausalLM
from mechanisms import losses, parameter_average, resource_ledger, rms_norm, training_cost, two_layer


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    with Path(path).open("x", encoding="utf8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def require_raises(function, expected=ValueError):
    try:
        function()
    except expected:
        return
    raise AssertionError(f"Expected {expected.__name__}")


def meta_counts(models):
    manifest = json.loads((ROOT / "research/manifests/olmo-model-cards.json").read_text(encoding="utf8"))
    records = {row["model"]: row for row in manifest["models"]}
    rows = []
    for model in models:
        sources = records[model["name"]]["sources"]
        source = next(row for row in sources if row["id"].endswith("/config.json"))
        path = ROOT / source["path"]
        assert digest(path) == source["sha256"] == model["source_sha256"]
        raw = json.loads(path.read_text(encoding="utf8"))
        fields = {
            "width": "hidden_size", "layers": "num_hidden_layers", "q_heads": "num_attention_heads",
            "kv_heads": "num_key_value_heads", "ffn": "intermediate_size", "vocab": "vocab_size",
            "context": "max_position_embeddings",
        }
        for lab_key, hf_key in fields.items():
            assert model[lab_key] == raw[hf_key], (model["name"], lab_key)
        assert model["head_dim"] == raw.get("head_dim", raw["hidden_size"] // raw["num_attention_heads"])
        assert raw["attention_bias"] is False and raw["tie_word_embeddings"] is False
        config_class, model_class = ((Olmo3Config, Olmo3ForCausalLM) if raw["model_type"] == "olmo3"
                                     else (Olmo2Config, Olmo2ForCausalLM))
        config = config_class.from_dict(raw)
        config._attn_implementation = "eager"  # No attention is executed.
        with torch.device("meta"):
            instance = model_class(config)
        parameters = list(instance.named_parameters())
        buffers = list(instance.named_buffers())
        assert parameters and all(value.is_meta for _, value in parameters)
        assert all(value.is_meta for _, value in buffers)
        count = sum(value.numel() for _, value in parameters)
        expected = resource_ledger(model, 1, model["context"])["parameters"]
        assert count == expected, (model["name"], count, expected)
        assert instance.lm_head.weight is not instance.model.embed_tokens.weight
        if raw["model_type"] == "olmo3":
            full_layers = sum(layer.self_attn.sliding_window is None for layer in instance.model.layers)
            assert full_layers == model["global_layers"]
            assert all(layer.self_attn.sliding_window in (None, model["window"]) for layer in instance.model.layers)
        categories = {}
        for name, value in parameters:
            if name == "model.embed_tokens.weight": category = "embedding"
            elif name == "lm_head.weight": category = "lm_head"
            elif ".mlp." in name: category = "ffn"
            elif "norm" in name: category = "normalization"
            else: category = "attention_projections"
            categories[category] = categories.get(category, 0) + value.numel()
        rows.append(dict(name=model["name"], parameters=count, parameter_tensors=len(parameters),
                         buffer_tensors=len(buffers), all_parameters_meta=True, all_buffers_meta=True,
                         breakdown=categories, config_sha256=digest(path)))
        del instance, parameters, buffers
    return rows


def normalization_checks(generator):
    shape = (2, 7)
    x = torch.randn(shape, generator=generator, dtype=torch.float64)
    gain = 1.3 + torch.randn(shape[-1], generator=generator, dtype=torch.float64)
    eps = .03
    output = rms_norm(x, gain, eps)
    jac_x = torch.autograd.functional.jacobian(lambda flat: rms_norm(flat.reshape(shape), gain, eps).flatten(), x.flatten())
    jac_g = torch.autograd.functional.jacobian(lambda g: rms_norm(x, g, eps).flatten(), gain)
    oracle_x = torch.zeros_like(jac_x)
    oracle_g = torch.zeros_like(jac_g)
    oracle_output = torch.empty_like(x)
    for row in range(shape[0]):
        values = x[row].tolist()
        s = math.sqrt(math.fsum(value * value for value in values) / shape[-1] + eps)
        for i in range(shape[-1]):
            oracle_output[row, i] = values[i] * gain[i].item() / s
            oracle_g[row * shape[-1] + i, i] = values[i] / s
            for j in range(shape[-1]):
                oracle_x[row * shape[-1] + i, row * shape[-1] + j] = gain[i].item() * (
                    (1 / s if i == j else 0) - values[i] * values[j] / (shape[-1] * s ** 3))
    h = 1e-5
    fd_x = torch.empty_like(jac_x)
    fd_g = torch.empty_like(jac_g)
    for j in range(x.numel()):
        plus, minus = x.clone(), x.clone()
        plus.view(-1)[j] += h
        minus.view(-1)[j] -= h
        fd_x[:, j] = ((rms_norm(plus, gain, eps) - rms_norm(minus, gain, eps)) / (2*h)).flatten()
    for j in range(gain.numel()):
        plus, minus = gain.clone(), gain.clone()
        plus[j] += h
        minus[j] -= h
        fd_g[:, j] = ((rms_norm(x, plus, eps) - rms_norm(x, minus, eps)) / (2*h)).flatten()
    differences = dict(output_scalar=(output-oracle_output).abs().max().item(),
                       input_jacobian_analytic=(jac_x-oracle_x).abs().max().item(),
                       input_jacobian_finite_difference=(jac_x-fd_x).abs().max().item(),
                       gain_jacobian_analytic=(jac_g-oracle_g).abs().max().item(),
                       gain_jacobian_finite_difference=(jac_g-fd_g).abs().max().item())
    assert differences["input_jacobian_finite_difference"] < 1e-8
    assert differences["gain_jacobian_finite_difference"] < 1e-8
    assert max(differences[key] for key in differences if "finite" not in key) < 1e-14
    assert torch.equal(jac_x[:7, 7:], torch.zeros((7, 7), dtype=x.dtype))
    require_raises(lambda: rms_norm(x, torch.ones(6, dtype=x.dtype)))
    require_raises(lambda: rms_norm(x, gain, 0))
    return dict(input=x.tolist(), gain=gain.tolist(), epsilon=eps, finite_difference_h=h, max_absolute_errors=differences)


def loss_checks(generator):
    logits = torch.randn((5, 7), generator=generator, dtype=torch.float64, requires_grad=True)
    labels = torch.tensor([3, -100, 0, 6, -100])
    coefficient = .031
    ce, z = losses(logits, labels, coefficient)
    gradient, = torch.autograd.grad(ce + z, logits)
    oracle = torch.zeros_like(logits)
    ce_terms, z_terms = [], []
    count = sum(label != -100 for label in labels.tolist())
    for i, (row, target) in enumerate(zip(logits.tolist(), labels.tolist())):
        if target == -100: continue
        maximum = max(row)
        exps = [math.exp(value-maximum) for value in row]
        total = math.fsum(exps)
        log_total = maximum + math.log(total)
        ce_terms.append(log_total-row[target])
        z_terms.append(coefficient*log_total**2)
        for j, value in enumerate(exps):
            probability = value/total
            oracle[i, j] = (probability - (j == target) + 2*coefficient*log_total*probability) / count
    assert abs(ce.item()-math.fsum(ce_terms)/count) < 1e-14
    assert abs(z.item()-math.fsum(z_terms)/count) < 1e-14
    assert (gradient-oracle).abs().max() < 1e-14
    assert torch.equal(gradient[[1, 4]], torch.zeros((2, 7), dtype=logits.dtype))
    # Two unequal groups: one versus two valid targets, not two equal microbatch means.
    a = losses(logits[:2], labels[:2], coefficient)
    b = losses(logits[2:], labels[2:], coefficient)
    assert torch.allclose(ce+z, (a[0]+a[1]+2*(b[0]+b[1]))/3, atol=1e-14, rtol=0)
    return dict(valid_targets=count, coefficient=coefficient, ce=ce.item(), z=z.item(),
                max_combined_gradient_error=(gradient-oracle).abs().max().item(), ignored_gradient_zero=True)


def soup_checks(generator):
    x = torch.randn((11, 3), generator=generator, dtype=torch.float64)
    first = torch.randn((6, 3), generator=generator, dtype=torch.float64)
    second = torch.randn((2, 6), generator=generator, dtype=torch.float64)
    permutation = torch.tensor([3, 5, 0, 4, 1, 2])
    scales = torch.exp(torch.randn((6,), generator=generator, dtype=torch.float64))
    original = two_layer(x, first, second)
    cases = {}
    for name, other in {
        "permutation": (first[permutation], second[:, permutation]),
        "positive_rescaling": (first*scales[:, None], second/scales[None, :]),
    }.items():
        equivalent = two_layer(x, *other)
        averaged = two_layer(x, *parameter_average([(first, second), other], [.35, .65]))
        ensemble = .35*original+.65*equivalent
        unchanged = (original-equivalent).abs().max().item()
        changed = (averaged-ensemble).abs().max().item()
        assert unchanged < 1e-13 and changed > 1e-6
        cases[name] = dict(max_original_equivalent_error=unchanged, max_parameter_output_average_difference=changed)
    require_raises(lambda: parameter_average([(first, second)], [1.1]))
    require_raises(lambda: parameter_average([(first, second), (first[:5], second)], [.5, .5]))
    require_raises(lambda: parameter_average([(first, second), (first, second)], [-.1, 1.1]))
    require_raises(lambda: parameter_average([], []))
    return dict(shape=dict(inputs=list(x.shape), first=list(first.shape), second=list(second.shape)),
                mixing_weights=[.35, .65], cases=cases, four_invalid_inputs_rejected=True)


def lineage_checks():
    graph = {
        "pre": dict(tokens=113, parents=[]),
        "shared_mid": dict(tokens=17, parents=["pre"]),
        "a": dict(tokens=19, parents=["shared_mid"]),
        "b": dict(tokens=23, parents=["shared_mid"]),
        "a_copy": dict(tokens=0, parents=["a"]),
        "soup": dict(tokens=0, parents=["a", "a_copy", "b"]),
        "long": dict(tokens=29, parents=["soup"]),
        "unused": dict(tokens=997, parents=["pre"]),
    }
    result = training_cost(graph, "long")
    assert result["tokens"] == 201
    assert result["included_nodes"] == ["a", "a_copy", "b", "long", "pre", "shared_mid", "soup"]
    require_raises(lambda: training_cost({"x": dict(tokens=1, parents=["missing"])}, "x"))
    require_raises(lambda: training_cost({"x": dict(tokens=1, parents=["x"])}, "x"))
    require_raises(lambda: training_cost({"x": dict(tokens=True, parents=[])}, "x"))
    require_raises(lambda: training_cost({"x": dict(tokens=-1, parents=[])}, "x"))
    return dict(nodes=graph, result=result, four_invalid_graphs_rejected=True)


def cli_checks(output_dir):
    foreign = output_dir / "foreign-cwd"
    foreign.mkdir()
    report = output_dir / "lab-report.json"
    command = [sys.executable, "-X", "utf8", str(LAB / "run.py"), "--output", str(report)]
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
    first = subprocess.run(command, cwd=foreign, env=environment, capture_output=True, encoding="utf8", timeout=120)
    assert first.returncode == 0, (first.stdout, first.stderr)
    before = report.read_bytes()
    baseline = LAB / "runs/2026-09-20-cpu-v1/report.json"
    assert before == baseline.read_bytes(), "Foreign-cwd report differs from archived original report"
    second = subprocess.run(command, cwd=foreign, env=environment, capture_output=True, encoding="utf8", timeout=120)
    assert second.returncode == 2 and "output already exists" in second.stderr
    assert before == report.read_bytes()
    return dict(first_returncode=first.returncode, first_stdout=first.stdout.strip(),
                entire_report_byte_equal_to_baseline=True, report_sha256=digest(report),
                baseline=str(baseline.relative_to(ROOT)).replace("\\", "/"),
                refused_overwrite_returncode=second.returncode, refused_overwrite_stderr=second.stderr.strip(),
                rejected_overwrite_preserved_bytes=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    expected_parent = (ROOT / "research/reading").resolve()
    if out.parent != expected_parent or not out.name.startswith("olmo-lab47-review-"):
        parser.error("output-dir must be a fresh research/reading/olmo-lab47-review-* directory")
    if out.exists(): parser.error("output directory already exists")
    out.mkdir()
    torch.set_num_threads(1)
    sources = {name: digest(LAB/name) for name in ["mechanisms.py", "checks.py", "run.py", "models.json", "README.md"]}
    models = json.loads((LAB / "models.json").read_text(encoding="utf8"))["models"]
    generator = torch.Generator().manual_seed(47047)
    result = dict(scope="Six meta models for parameter counts only; original small CPU tensors and CLI behavior. No real OLMo inference, training, throughput or peak-memory measurement.",
                  torch=torch.__version__, transformers=transformers.__version__, seed=47047,
                  lab_source_sha256=sources, review_script_sha256=digest(__file__),
                  meta_counts=meta_counts(models), normalization=normalization_checks(generator),
                  losses=loss_checks(generator), soup=soup_checks(generator), lineage=lineage_checks(),
                  cli=cli_checks(out))
    assert sources == {name: digest(LAB/name) for name in sources}, "Lab changed during review"
    result["lab_sources_unchanged_during_review"] = True
    dump(out / "review.json", result)
    print(json.dumps(dict(meta_models=len(result["meta_counts"]), rms_errors=result["normalization"]["max_absolute_errors"],
                          parameters={row["name"]: row["parameters"] for row in result["meta_counts"]},
                          cli_equal=result["cli"]["entire_report_byte_equal_to_baseline"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
