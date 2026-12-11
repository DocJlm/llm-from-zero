"""四个位置的稀疏注意力。只用标准库，列出选择和两个头各自的权重。"""
import argparse
import json
import math

INDEX_SCORES = (
    (1, 3, 2, 4),
    (2, 1, 4, 3),
    (1, 4, 2, 3),
    (4, 2, 3, 1),
)
HEAD_SCORES = ((0, 1, 2, 3), (2, -1, 0, 1))


def masked_softmax(scores, selected):
    peak = max(scores[i] for i in selected)
    values = [math.exp(score - peak) if i in selected else 0.0
              for i, score in enumerate(scores)]
    normalizer = sum(values)
    return [value / normalizer for value in values]


def select(position, budget, decode=False):
    """None 表示被因果条件挡掉的空位，不为同分的未来编号规定次序。"""
    if not 0 <= position < len(INDEX_SCORES) or not 1 <= budget <= len(INDEX_SCORES):
        raise ValueError("位置须为 0–3，名额须为 1–4")
    scores = INDEX_SCORES[position]
    width = min(budget, position + 1) if decode else budget
    ranked = sorted(range(position + 1), key=scores.__getitem__, reverse=True)
    selected = ranked[:width]
    slots = selected + [None] * (width - len(selected))
    return {
        "position": position,
        "budget": budget,
        "mode": "decode" if decode else "prefill",
        "slots": slots,
        "weights": [masked_softmax(head, selected) for head in HEAD_SCORES],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--position", type=int, choices=range(4), default=0, help="从 0 开始的查询位置")
    parser.add_argument("--budget", type=int, choices=range(1, 5), default=2, help="最多选几个位置")
    parser.add_argument("--decode", action="store_true", help="逐词解码，只读到当前位置")
    args = parser.parse_args()
    print(json.dumps(select(args.position, args.budget, args.decode), indent=2))
