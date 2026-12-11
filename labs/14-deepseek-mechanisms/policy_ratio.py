"""用中心差分检查 V3.2 式（7）的梯度，再逐句检查式（9）的遮挡条件。"""
import argparse
import json
import math

OLD = (0.50, 0.25, 0.25)
CURRENT = (0.20, 0.30, 0.50)
REFERENCE = (0.10, 0.60, 0.30)
LOGITS = [math.log(p) for p in CURRENT]


def objectives(logits):
    values = [math.exp(z) for z in logits]
    total = sum(values)
    current = [v / total for v in values]
    exact = weighted = frozen = 0.0
    for old, now, center, ref in zip(OLD, current, CURRENT, REFERENCE):
        u = ref / now
        k3 = u - math.log(u) - 1
        exact += now * math.log(now / ref)
        weighted += old * (now / old) * k3
        # 扰动 logit 时，外层比值固定在中心点，k3 内的概率仍然变化。
        frozen += old * (center / old) * k3
    return {"exact": exact, "equation_7": weighted, "detached": frozen}


def finite_differences():
    step = 1e-5
    result = {key: {"value": value, "gradient": []}
              for key, value in objectives(LOGITS).items()}
    for i in range(len(LOGITS)):
        left, right = LOGITS.copy(), LOGITS.copy()
        left[i] -= step
        right[i] += step
        low, high = objectives(left), objectives(right)
        for key, row in result.items():
            row["gradient"].append((high[key] - low[key]) / (2 * step))
    return result


def sequence_masks(threshold):
    responses = ["A", "AC", "AA", "CC"]
    rewards = [0, 0, 1, 1]
    average = sum(rewards) / len(rewards)
    log_ratio = {key: math.log(o / q) for key, o, q in zip("ABC", OLD, CURRENT)}
    rows = []
    for response, reward in zip(responses, rewards):
        advantage = reward - average
        mean = sum(log_ratio[token] for token in response) / len(response)
        mask = 0 if advantage < 0 and mean > threshold else 1
        rows.append(dict(response=response, advantage=advantage, log_mean=mean, mask=mask))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=0.2, help="式（9）的示例阈值")
    args = parser.parse_args()
    if not math.isfinite(args.threshold) or args.threshold < 0:
        parser.error("阈值应为有限的非负数")
    print(json.dumps({"kl": finite_differences(), "masks": sequence_masks(args.threshold)}, indent=2))
