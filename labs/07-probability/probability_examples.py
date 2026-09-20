"""Small finite-probability examples; all data are authored, not model outputs."""

import math
from statistics import NormalDist

import numpy as np


def joint_from_counts(values):
    """Rows are review status; columns are answer status in the chapter example."""
    counts = np.asarray(values, dtype=np.float64)
    if counts.ndim != 2 or 0 in counts.shape:
        raise ValueError("频数表必须是非空二维数组")
    if not np.isfinite(counts).all() or (counts < 0).any():
        raise ValueError("频数必须是非负有限数")
    if not np.equal(counts, np.floor(counts)).all():
        raise ValueError("本实验只接受整数次计数")
    total = float(counts.sum())
    if not math.isfinite(total) or total <= 0:
        raise ValueError("频数总和必须是正的有限数")
    return counts / total


def column_given_row(counts, row, column):
    """P(column event | row event), rejecting empty conditioning groups."""
    joint = joint_from_counts(counts)
    if type(row) is not int or type(column) is not int:
        raise ValueError("行列编号必须是整数")
    if not (0 <= row < joint.shape[0] and 0 <= column < joint.shape[1]):
        raise ValueError("行列编号超出范围")
    denominator = float(joint[row].sum())
    if denominator == 0:
        raise ValueError("条件组没有记录，不能计算条件比例")
    return float(joint[row, column] / denominator)


def variance_of_records(values, sample_estimate=False):
    """Describe these values, or use n-1 for an iid population-variance estimate."""
    sample = np.asarray(values, dtype=np.float64)
    if sample.ndim != 1 or sample.size == 0 or not np.isfinite(sample).all():
        raise ValueError("记录必须是非空的一维有限数数组")
    if type(sample_estimate) is not bool:
        raise ValueError("sample_estimate 必须明确写 True 或 False")
    ddof = 1 if sample_estimate else 0
    if sample.size <= ddof:
        raise ValueError("无偏方差估计至少需要两条记录")
    return float(sample.var(ddof=ddof))


def check_distribution(values):
    """Accept an already-normalized finite discrete distribution."""
    p = np.asarray(values, dtype=np.float64)
    if p.ndim != 1 or p.size == 0:
        raise ValueError("分布需要非空的一维数组")
    if not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
        raise ValueError("每项概率必须是 0 到 1 的有限数")
    if not np.isclose(p.sum(), 1.0, rtol=0, atol=1e-12):
        raise ValueError("概率之和必须为 1")
    return p


def log_unit(base):
    if not math.isfinite(base) or base <= 1:
        raise ValueError("本例的信息单位要求底数大于 1")
    return math.log(base)


def cross_entropy(p_values, q_values, base=math.e):
    """Average -log(q) using p as weights; do not clip or drop impossible targets."""
    p = check_distribution(p_values)
    q = check_distribution(q_values)
    if p.shape != q.shape:
        raise ValueError("两个分布的类别数必须相同")
    unit = log_unit(base)
    active = p > 0
    if (q[active] == 0).any():
        return math.inf
    return float(-(p[active] * np.log(q[active])).sum() / unit)


def entropy(values, base=math.e):
    return cross_entropy(values, values, base)


def kl_divergence(p_values, q_values, base=math.e):
    """D_KL(p || q); each summand can be negative, so do not take abs."""
    p = check_distribution(p_values)
    q = check_distribution(q_values)
    if p.shape != q.shape:
        raise ValueError("两个分布的类别数必须相同")
    unit = log_unit(base)
    active = p > 0
    if (q[active] == 0).any():
        return math.inf
    # Subtract logs, avoiding overflow in an unnecessary p / q ratio.
    terms = p[active] * (np.log(p[active]) - np.log(q[active]))
    return float(terms.sum() / unit)


def mean_nll(probabilities, labels):
    """Each row predicts one record; integer labels select its observed class."""
    rows = np.asarray(probabilities, dtype=np.float64)
    targets = np.asarray(labels)
    if rows.ndim != 2 or 0 in rows.shape:
        raise ValueError("概率需要形状为 (记录数, 类别数) 的非空数组")
    if targets.ndim != 1 or targets.size != rows.shape[0]:
        raise ValueError("每条记录需要一个类别编号")
    if not np.issubdtype(targets.dtype, np.integer):
        raise ValueError("类别编号必须是整数")
    if (targets < 0).any() or (targets >= rows.shape[1]).any():
        raise ValueError("类别编号超出范围")
    for row in rows:
        check_distribution(row)
    selected = rows[np.arange(targets.size), targets]
    if (selected == 0).any():
        return math.inf
    return float(-np.log(selected).mean())


def main():
    counts = [[9, 3], [2, 6]]
    joint = joint_from_counts(counts)
    print("联合表：")
    print(joint)
    print("复习边缘概率：", joint.sum(axis=1))
    print("对错边缘概率：", joint.sum(axis=0))
    print("P(答对 | 复习)：", round(column_given_row(counts, 0, 0), 6))
    # Transpose exchanges the meanings of rows and columns.
    reversed_counts = np.asarray(counts).T
    print("P(复习 | 答对)：", round(column_given_row(reversed_counts, 0, 0), 6))
    print("被标记后实际有误：", round(9 / (9 + 99), 6))

    records = [0, 1, 1, 2]
    print("这四条的方差：", variance_of_records(records))
    print("无偏方差估计：", round(variance_of_records(records, True), 6))
    distribution = NormalDist(mu=0.0, sigma=0.1)
    print("正态中心密度：", round(distribution.pdf(0), 6))
    print("正负一个标准差内的概率：",
          round(distribution.cdf(0.1) - distribution.cdf(-0.1), 6))

    p = [0.75, 0.25]
    print("H(p)，bit：", round(entropy(p, base=2), 6))
    for q in (p, [0.5, 0.5], [0.99, 0.01]):
        print("q =", q, "交叉熵，bit：", round(cross_entropy(p, q, base=2), 6))
    print("KL(p || 均匀)，nat：", round(kl_divergence(p, [0.5, 0.5]), 6))
    print("KL(均匀 || p)，nat：", round(kl_divergence([0.5, 0.5], p), 6))
    rows = [[0.8, 0.2], [0.7, 0.3], [0.9, 0.1], [0.4, 0.6]]
    print("四条平均 NLL，nat/条：", round(mean_nll(rows, [0, 0, 0, 1]), 6))
    print("预测排除实际可能结果：", cross_entropy(p, [1, 0]))

    rng = np.random.default_rng(2026)
    draws = rng.choice(3, size=1000, replace=True, p=[0.5, 0.3, 0.2])
    print("人工类别分布的 1000 次抽样频率：",
          [int((draws == i).sum()) / len(draws) for i in range(3)])


if __name__ == "__main__":
    main()
