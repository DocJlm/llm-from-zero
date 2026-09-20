"""Research check: local source meta shapes and tiny CPU arithmetic; no weights/network."""
import hashlib
import json
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".references/openai/gpt-oss"
sys.path.insert(0, str(SOURCE))
from gpt_oss.torch.model import ModelConfig, Transformer, sdpa, swiglu
from gpt_oss.torch.weights import Checkpoint, FP4_VALUES


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = json.loads((ROOT / "research/manifests/gpt-oss-config-sources.json").read_text())
    models = []
    for source in (r for r in sources["sources"] if r["path"] == "original/config.json"):
        config = ModelConfig(**source["parsed_configuration"])
        # Meta tensors have shapes/dtypes but no model weight storage or values.
        model = Transformer(config, device=torch.device("meta"))
        names = {name: value.numel() for name, value in model.named_parameters()}
        parts = {
            "embedding": names["embedding.weight"],
            "unembedding": names["unembedding.weight"],
            "final_norm": names["norm.scale"],
            "attention": sum(v for n, v in names.items() if ".attn." in n),
            "mlp": sum(v for n, v in names.items() if ".mlp." in n),
        }
        L, E, d, I, V = (config.num_hidden_layers, config.num_experts,
                          config.hidden_size, config.intermediate_size, config.vocab_size)
        q, kv, h = config.num_attention_heads, config.num_key_value_heads, config.head_dim
        # Independent affine shape formula, including each bias, sink and norm.
        attention = d * (q + 2 * kv) * h + (q + 2 * kv) * h + q * h * d + d + q + d
        one_expert = 3 * d * I + 2 * I + d
        router_norm = d * E + E + d
        calculated = 2 * V * d + L * (attention + E * one_expert + router_norm) + d
        assert calculated == sum(parts.values()) == sum(names.values())
        expert_parameters = sum(v for n, v in names.items() if ".mlp.mlp" in n)
        active = calculated - parts["embedding"] - expert_parameters + L * config.experts_per_token * one_expert
        weights = sum(v for n, v in names.items() if ".mlp.mlp" in n and n.endswith("weight"))
        assert weights % 32 == 0
        # MXFP4: 16 packed bytes + one scale byte per 32 values, others assumed BF16.
        storage_bytes = weights // 32 * 17 + (calculated - weights) * 2
        models.append({"repository": source["repository"], "commit": source["commit"],
                       "parts": parts, "total": calculated, "paper_active_convention": active,
                       "expert_matrix_parameters": weights, "conditional_mxfp4_gib": storage_bytes / 2**30,
                       "conditional_all_bf16_gib": calculated * 2 / 2**30,
                       "kv_all_layers_full_131072_gib": 2 * L * 131072 * kv * h * 2 / 2**30,
                       "kv_half_layers_keep_128_only_gib": 2 * (L // 2) * (131072 + 128) * kv * h * 2 / 2**30})

    q = torch.zeros(3, 1, 1, 1)
    k = torch.zeros(3, 1, 1)
    v = torch.ones(3, 1, 1)
    sink_full = sdpa(q, k, v, torch.tensor([0.]), 1.).flatten()
    sink_window = sdpa(q, k, v, torch.tensor([0.]), 1., 2).flatten()
    torch.testing.assert_close(sink_full, torch.tensor([1/2, 2/3, 3/4]))
    torch.testing.assert_close(sink_window, torch.tensor([1/2, 2/3, 2/3]))

    # Exercise the actual upstream unpacker on synthetic bytes, not a checkpoint.
    arrays = {"blocks": torch.tensor([[[0x21] * 16, [0xA9] * 16]], dtype=torch.uint8),
              "scales": torch.tensor([[127, 128]], dtype=torch.uint8)}
    checkpoint = object.__new__(Checkpoint)
    checkpoint.tensor_name_to_file = {key: "synthetic; no file" for key in arrays}
    checkpoint._get_tensor = lambda name: arrays[name]
    decoded = checkpoint._get_mxfp4_tensor("blocks", "scales", dtype=torch.float32)
    expected = torch.tensor([[.5, 1.] * 16 + [-1., -2.] * 16])
    torch.testing.assert_close(decoded, expected, rtol=0, atol=0)
    assert (16 * 8 + 8) / 32 == 4.25

    output = {"scope": "meta model shapes plus synthetic CPU operations, not model inference",
              "torch": torch.__version__, "python": sys.version.split()[0],
              "program_sha256": sha(Path(__file__)),
              "source_sha256": {name: sha(SOURCE / name) for name in
                                  ["gpt_oss/torch/model.py", "gpt_oss/torch/weights.py"]},
              "models": models, "sink_full": sink_full.tolist(), "sink_window_2": sink_window.tolist(),
              "synthetic_mxfp4": {"blocks": arrays["blocks"].tolist(), "scales": arrays["scales"].tolist(),
                                   "decoded": decoded.tolist(), "bits_per_value": 4.25},
              "swiglu_input": [[0.,10.],[1.,0.],[10.,-10.]],
              "swiglu_output": swiglu(torch.tensor([[0.,10.],[1.,0.],[10.,-10.]])).flatten().tolist()}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
