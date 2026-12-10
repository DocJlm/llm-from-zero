"""Use exact fractions to predict the next binary result under an integer-shape Beta prior."""
import argparse
from fractions import Fraction
import json


def summarize(outcomes, alpha, beta):
    if type(alpha) is not int or type(beta) is not int or min(alpha, beta) < 1:
        raise ValueError("这个练习的两个先验形状参数须为正整数")
    if not isinstance(outcomes, str) or any(symbol not in "01" for symbol in outcomes):
        raise ValueError("观测只接受 1 和 0，其中 1 表示通过")
    successes = outcomes.count("1")
    failures = outcomes.count("0")
    a = alpha + successes
    b = beta + failures
    # With positive integer shapes the only flat case is Beta(1, 1).
    mode = "任意 0 到 1 之间的值" if a == b == 1 else str(Fraction(a-1, a+b-2))
    return {
        "observations": outcomes, "successes": successes, "failures": failures,
        "prior": [alpha, beta], "posterior": [a, b],
        "mle": str(Fraction(successes, len(outcomes))) if outcomes else None,
        "map": mode,
        "predict_one": str(Fraction(a, a+b)),
        "predict_both": str(Fraction(a, a+b) * Fraction(a+1, a+b+1)),
    }


def main():
    parser = argparse.ArgumentParser(description="同一个未知通过率下的四次观察与下一次预测")
    parser.add_argument("outcomes", nargs="?", default="1101", help="按顺序记录通过 1、未通过 0")
    parser.add_argument("--alpha", type=int, default=2)
    parser.add_argument("--beta", type=int, default=3)
    args = parser.parse_args()
    try:
        result = summarize(args.outcomes, args.alpha, args.beta)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
