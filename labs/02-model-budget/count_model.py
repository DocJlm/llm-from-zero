"""Count a NeoX-style dense decoder without allocating its weight matrices.

Assumptions: biased QKV/output projections, biased two-layer GELU MLP,
two affine LayerNorms per block, a final LayerNorm, no output-head bias.
This is deliberately not a parameter counter for every Transformer family.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Architecture:
    vocabulary: int = 50_304
    width: int = 512
    layers: int = 6
    heads: int = 8
    feedforward: int = 2_048
    tied_embeddings: bool = False

    def __post_init__(self) -> None:
        for name in ("vocabulary", "width", "layers", "heads", "feedforward"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if self.width % self.heads:
            raise ValueError("width must be divisible by heads")
        if type(self.tied_embeddings) is not bool:
            raise ValueError("tied_embeddings must be boolean")


def count_parameters(config: Architecture) -> dict[str, int]:
    """Count distinct parameter elements, including learned biases and norms."""
    v, d, layers, m = (
        config.vocabulary, config.width, config.layers, config.feedforward
    )
    return {
        "input_embedding": v * d,
        "attention": layers * (3 * d * d + 3 * d + d * d + d),
        "feedforward": layers * (d * m + m + m * d + d),
        "block_layer_norms": layers * 4 * d,
        "final_layer_norm": 2 * d,
        # Sharing one matrix creates a second use, not a second parameter.
        "separate_output_embedding": 0 if config.tied_embeddings else v * d,
    }


def describe(config: Architecture) -> dict:
    parts = count_parameters(config)
    total = sum(parts.values())
    non_embedding = total - parts["input_embedding"] - parts["separate_output_embedding"]
    return {
        "architecture": asdict(config),
        "parameters_by_component": parts,
        "total_parameters": total,
        "non_embedding_parameters": non_embedding,
        "parameter_bytes": {"fp32": total * 4, "fp16_or_bf16": total * 2},
        "excludes": ["buffers", "activations", "KV cache", "gradients", "optimizer", "runtime"],
    }


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("请输入正整数，例如 512") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError("数值必须大于 0")
    return value


def main() -> None:
    # Keep Chinese output and redirected logs in the same encoding on Windows.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="只数参数，不加载模型，不占用 GPU。")
    parser.add_argument("--vocabulary", type=positive_int, default=50_304)
    parser.add_argument("--width", type=positive_int, default=512)
    parser.add_argument("--layers", type=positive_int, default=6)
    parser.add_argument("--heads", type=positive_int, default=8)
    parser.add_argument("--feedforward", type=positive_int, default=2_048)
    parser.add_argument("--tied-embeddings", action="store_true")
    parser.add_argument("--json", action="store_true", help="输出便于程序读取的 JSON")
    args = parser.parse_args()
    try:
        config = Architecture(
            args.vocabulary, args.width, args.layers, args.heads,
            args.feedforward, args.tied_embeddings,
        )
    except ValueError as exc:
        parser.error(str(exc))
    result = describe(config)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print("计数条件：有偏置的 NeoX 风格 Dense 解码器；不加载任何权重。")
    labels = {
        "input_embedding": "输入词嵌入",
        "attention": "全部注意力投影",
        "feedforward": "全部前馈网络",
        "block_layer_norms": "各层归一化",
        "final_layer_norm": "末尾归一化",
        "separate_output_embedding": "独立输出矩阵",
    }
    for key, count in result["parameters_by_component"].items():
        print(f"{labels[key]}：{count:,}")
    print(f"总参数：{result['total_parameters']:,}")
    print(f"非词嵌入参数：{result['non_embedding_parameters']:,}")
    size = result["parameter_bytes"]["fp16_or_bf16"]
    print(f"FP16/BF16 参数载荷：{size:,} 字节 = {size / 1e6:.6f} MB")
    print("运行内存还需要缓冲区、中间结果和运行库等；此处没有估算运行峰值。")


if __name__ == "__main__":
    main()
