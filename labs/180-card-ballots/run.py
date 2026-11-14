"""Compare a uniformly sampled attempt, any correct attempt, and the chosen final answer."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from math import comb
from pathlib import Path

HERE=Path(__file__).resolve().parent


def aggregate(answers, rule):
    completed=[a for a in answers if a is not None]
    if not completed:
        return None
    if rule=='first':
        return completed[0]
    if rule!='vote':
        raise ValueError(rule)
    counts=Counter(completed)
    return max(completed,key=lambda a:counts[a])


def score(data,k,rule):
    rows=[]
    for item in data:
        ballots=item['ordered_labels']
        gold=item['printed_label']
        n=len(ballots)
        if not 1<=k<=n:
            raise ValueError('k 须在 1 和每题记录数之间')
        c=ballots.count(gold)
        subsets=comb(n,k)
        final=sum(aggregate(group,rule)==gold for group in combinations(ballots,k))
        none=sum(all(a is None for a in group) for group in combinations(ballots,k))
        coverage=subsets-comb(n-c,k)
        rows.append(dict(card=item['card'],registered=n,correct=c,subsets=subsets,covered=coverage,
                         final_correct=final,all_missing=none,single=str(Fraction(c,n)),
                         any_correct=str(Fraction(coverage,subsets)),selected=str(Fraction(final,subsets))))
    means={field:str(sum(Fraction(r[field]) for r in rows)/len(rows)) for field in ('single','any_correct','selected')}
    return dict(k=k,rule=rule,cards=rows,macro=means)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--k',type=int,default=3,choices=range(1,6))
    parser.add_argument('--rule',choices=['first','vote'],default='vote')
    args=parser.parse_args()
    print(json.dumps(score(json.loads((HERE/'cards.json').read_bytes()),args.k,args.rule),indent=2,ensure_ascii=False))
