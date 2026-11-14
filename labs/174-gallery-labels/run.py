"""Evaluate six original museum labels with two questions and artificial yes/no logits."""
import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {'made':'这张卡明确给了制作年份吗？', 'room':'这张卡明确给了现在的展厅吗？'}


def probability(yes, no):
    gap = yes - no
    if gap >= 0:
        return 1 / (1 + math.exp(-gap))
    e = math.exp(gap)
    return e / (1 + e)


def rates(tp, fp, fn):
    def ratio(n, d):
        return n/d if d else None
    return {'precision': ratio(tp, tp+fp), 'recall': ratio(tp, tp+fn),
            'f1': ratio(2*tp, 2*tp+fp+fn)}


def evaluate(cards, question, threshold, include_equal=False):
    rows = []
    counts = dict(tp=0, fp=0, fn=0, tn=0)
    for card in cards:
        yes, no = card['logits'][question]
        prob = probability(yes, no)
        predicted = prob >= threshold if include_equal else prob > threshold
        label = card['labels'][question]
        outcome = ('t' if predicted==label else 'f') + ('p' if predicted else 'n')
        counts[outcome] += 1
        rows.append(dict(id=card['id'], score=prob, actual=label, predicted=predicted, outcome=outcome))
    return dict(question=QUESTIONS[question], threshold=threshold, include_equal=include_equal, rows=rows,
                counts=counts, **rates(counts['tp'],counts['fp'],counts['fn']))


def cards():
    return json.loads((HERE/'labels.json').read_bytes())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--question', choices=QUESTIONS, default='made')
    ap.add_argument('--threshold', type=float, choices=[.25,.5,.75,.95], default=.5)
    ap.add_argument('--include-equal', action='store_true', help='Count equality as a positive prediction.')
    args = ap.parse_args()
    print(json.dumps(evaluate(cards(), args.question, args.threshold, args.include_equal), ensure_ascii=False, indent=2))
