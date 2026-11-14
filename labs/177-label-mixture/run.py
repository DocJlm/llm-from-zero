"""Fit smoothed categorical predictors and compare mixture weights on held-out label counts."""
import argparse
from itertools import product
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fit(domains, weights):
    probs = {}
    for side in domains[0]['train']:
        counts = [sum(w*d['train'][side][j] for d,w in zip(domains,weights)) for j in range(3)]
        probs[side] = [(n+1)/(sum(counts)+3) for n in counts]
    return probs


def measure(predictor, domain):
    totals = domain['validation']
    n = sum(sum(c) for c in totals.values())
    loss = -sum(count*math.log(prob) for side,counts in totals.items()
                for count,prob in zip(counts,predictor[side])) / n
    return n,loss


def evaluate():
    domains = json.loads((HERE/'counts.json').read_bytes())['domains']
    references = [measure(fit(domains,[float(i==j) for j in range(3)]),d)[1]
                  for i,d in enumerate(domains)]
    rows = []
    for a,b in product(range(5),repeat=2):
        c = 4-a-b
        if c<0: continue
        w = [a/4,b/4,c/4]
        predictor = fit(domains,w)
        observations = [measure(predictor,d) for d in domains]
        gaps = [loss-ref for (_,loss),ref in zip(observations,references)]
        total = sum(n for n,_ in observations)
        rows.append(dict(quarters=[a,b,c],probabilities=predictor,
                         domain_nll=[loss for _,loss in observations],relative_nll=gaps,
                         macro=sum(gaps)/3,worst=max(gaps),
                         micro=sum(n*gap for (n,_),gap in zip(observations,gaps))/total))
    return dict(domains=[d['name'] for d in domains], reference_nll=references, rows=rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metric',choices=('macro','worst','micro'),default='macro')
    a=ap.parse_args()
    result=evaluate()
    best=min(result['rows'],key=lambda r:r[a.metric])
    print(json.dumps(dict(metric=a.metric,domains=result['domains'],reference_nll=result['reference_nll'],best=best),
                     ensure_ascii=False,indent=2))
