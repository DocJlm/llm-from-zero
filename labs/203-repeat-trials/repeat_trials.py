"""Move successes between tasks, keeping the total fixed. Pure arithmetic, no model calls."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from math import sqrt
from pathlib import Path


def allocate(moves):
    """From the balanced table, take from the left and fill from the right."""
    if type(moves) is not int or not 0 <= moves <= 110:
        raise ValueError("移动次数需要是 0 到 110 的整数")
    counts = [7] * 5 + [8] * 65
    left, right = 0, len(counts) - 1
    for _ in range(moves):
        while counts[left] == 0:
            left += 1
        while counts[right] == 10:
            right -= 1
        counts[left] -= 1
        counts[right] += 1
    return counts


def measure(counts, trials=10):
    """Equal-size groups. The two variance estimates use different assumptions."""
    if type(trials) is not int or trials < 1 or len(counts) < 2:
        raise ValueError("至少需要两道题，每题重复次数必须是正整数")
    if any(type(v) is not int or not 0 <= v <= trials for v in counts):
        raise ValueError("每题答对次数必须是 0 到重复次数之间的整数")
    n = len(counts)
    rates = [Fraction(v, trials) for v in counts]
    mean = sum(rates) / n
    task_var = sum((v - mean) ** 2 for v in rates) / (n * (n - 1))
    trial_var = mean * (1 - mean) / (n * trials)
    frequencies = Counter(counts)
    return {
        "tasks": n,
        "attempts": n * trials,
        "successes": sum(counts),
        "percent": round(100 * float(mean), 1),
        "by_task": round(100 * sqrt(task_var), 4),
        "by_attempt": round(100 * sqrt(trial_var), 4),
        "histogram": [frequencies[k] for k in range(trials + 1)],
    }


def sweep():
    rows = []
    for step in range(111):
        counts = allocate(step)
        row = measure(counts)
        rows.append([step, row["by_task"], row["by_attempt"], *row["histogram"]])
    return {
        "kind": "constructed",
        "fields": ["moves", "by_task", "by_attempt"] + ["correct_" + str(i) for i in range(11)],
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="每题十次的手算练习，标准误单位为百分点")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--moves", type=int, default=0, help="从较均匀的分配出发移动几次")
    group.add_argument("--counts", help="输入各题答对数，例如 7,7,8,8")
    group.add_argument("--check", action="store_true", help="重算全部预设，与随包文件比较")
    args = parser.parse_args()
    if args.check:
        expected = json.loads(Path(__file__).with_name("reference.json").read_bytes())
        if sweep() != expected:
            parser.error("复算结果与 reference.json 不同")
        print("111 组分配全部吻合")
        return
    try:
        if args.counts is None:
            values = allocate(args.moves)
        else:
            values = [int(v.strip()) for v in args.counts.split(",")]
        result = measure(values)
    except ValueError as err:
        parser.error(str(err))
    print("每题答对数", " ".join(map(str, values)))
    print("共 {tasks} 题，答对 {successes}/{attempts} 次，正确率 {percent:.1f}%".format(**result))
    print("按题估计的标准误 {by_task:.4f} 个百分点".format(**result))
    print("假设各次同分布且独立 {by_attempt:.4f} 个百分点".format(**result))


if __name__ == "__main__":
    main()
