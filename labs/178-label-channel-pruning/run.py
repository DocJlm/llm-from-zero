"""Prune an original two-layer label predictor and distill the surviving output weights."""
import argparse
from itertools import combinations
import json
from math import exp, log
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def project(matrix, vector):
    return [sum(a*b for a,b in zip(row,vector,strict=True)) for row in matrix]


def hidden(up, x):
    return [max(0, v)**2 for v in project(up,x)]


def probabilities(scores):
    scaled = [exp(v-max(scores)) for v in scores]
    return [v/sum(scaled) for v in scaled]


def divergence(teacher, student):
    return sum(p*log(p/q) for p,q in zip(teacher,student,strict=True))


def evaluate(up, down, cases, targets):
    return sum(divergence(target,probabilities(project(down,hidden(up,x))))
               for x,target in zip(cases,targets,strict=True))/len(cases)


def fit_step(up, down, cases, targets, rate):
    grad = [[0.0]*len(up) for _ in down]
    for x,target in zip(cases,targets,strict=True):
        h = hidden(up,x)
        student = probabilities(project(down,h))
        for i,(p,q) in enumerate(zip(target,student,strict=True)):
            for j,value in enumerate(h):
                grad[i][j] += (q-p)*value/len(cases)
    return [[w-rate*g for w,g in zip(row,gr,strict=True)] for row,gr in zip(down,grad,strict=True)]


def experiment(data):
    up,down = data['up'],data['down']
    train,test = data['recovery'],data['validation']
    def targets(cases):
        return [probabilities(project(down,hidden(up,x))) for x in cases]
    train_targets, test_targets = targets(train), targets(test)
    rankings = {}
    for name,cases in data['calibration'].items():
        scores = [sum(hidden(up,x)[j] for x in cases)/len(cases) for j in range(len(up))]
        chosen = sorted(range(len(up)), key=lambda j:(-scores[j],j))[:2]
        rankings[name] = dict(mean_activation=scores, keep=sorted(chosen))
    rows = []
    for keep in combinations(range(len(up)),2):
        narrow_up = [up[j] for j in keep]
        narrow_down = [[row[j] for j in keep] for row in down]
        fitted = fit_step(narrow_up,narrow_down,train,train_targets,data['learning_rate'])
        rows.append(dict(keep=list(keep), recovery_kl_before=evaluate(narrow_up,narrow_down,train,train_targets),
                         recovery_kl_after=evaluate(narrow_up,fitted,train,train_targets),
                         validation_kl_before=evaluate(narrow_up,narrow_down,test,test_targets),
                         validation_kl_after=evaluate(narrow_up,fitted,test,test_targets)))
    return dict(calibration=rankings, candidates=rows)


if __name__ == '__main__':
    result = experiment(json.loads((ROOT/'labels.json').read_bytes()))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calibration', choices=result['calibration'])
    args = parser.parse_args()
    if args.calibration:
        policy = result['calibration'][args.calibration]
        result = dict(policy=policy, selected=next(r for r in result['candidates'] if r['keep']==policy['keep']))
    print(json.dumps(result,indent=2,ensure_ascii=False))
