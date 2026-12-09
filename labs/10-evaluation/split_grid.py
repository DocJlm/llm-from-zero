"""选四段训练，其余四段验证。组合内始终按 A1 到 D2 排列。"""
import argparse
from collections import Counter
from itertools import combinations
import json

from evaluation import DOCUMENTS, lookup_evaluate


def cases():
    rows = sorted(DOCUMENTS, key=lambda r: r["id"])
    for number, train in enumerate(combinations(rows, 4), 1):
        used = {row["id"] for row in train}
        valid = [r for r in rows if r["id"] not in used]
        report = lookup_evaluate(train, valid)
        shared = sorted(set(report["train_documents"]) & set(report["validation_documents"]))
        # 逐条保留预测依据。猜对未见文档与凭编号查到正确标签是两种情况。
        checks = []
        for row, guess in zip(valid, report["predictions"], strict=True):
            checks.append({
                "id": row["id"], "truth": row["label"], "guess": guess,
                "lookup": row["doc"] in report["mapping"], "correct": row["label"] == guess,
            })
        yield {"case": number, "train": report["train_ids"], "shared": shared,
               "fallback": report["fallback"], "checks": checks,
               "correct": sum(r["correct"] for r in checks)}


def summary(results):
    return Counter((len(r["shared"]), r["correct"]) for r in results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group()
    args.add_argument("--case", type=int, metavar="N", help="只显示第 N 种分法（1 至 70）")
    args.add_argument("--json", action="store_true", help="以 JSON 打印全部记录")
    opt = parser.parse_args()
    results = list(cases())
    if opt.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif opt.case is not None:
        if not 1 <= opt.case <= len(results):
            parser.error("编号必须在 1 至 70 之间")
        r = results[opt.case - 1]
        print("训练段落", *r["train"])
        print("两侧共有文档", "、".join(r["shared"]) or "无")
        print("没见过时猜", r["fallback"])
        for x in r["checks"]:
            source = "查表" if x["lookup"] else "回退"
            print(x["id"], source, "预测", x["guess"], "实际", x["truth"])
        print("验证答对", r["correct"], "/ 4")
    else:
        print("共有文档数  答对段数  分法数")
        for (shared, correct), count in sorted(summary(results).items()):
            print(f"{shared:>6} {correct:>9} {count:>8}")
        print("总分法", len(results), "总答对", sum(r["correct"] for r in results))


if __name__ == "__main__":
    main()
