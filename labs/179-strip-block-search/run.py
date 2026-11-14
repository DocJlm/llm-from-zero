"""Compare the sum of single-block ablations with joint ablation under a fixed state budget."""
import argparse
from itertools import combinations
import json
from math import exp, tanh
from pathlib import Path

HERE = Path(__file__).resolve().parent


def apply_block(xs, block):
    kind, a, b = block
    ys = []
    if kind == 'state':
        memory = 0.0
        for x in xs:
            memory = a*memory + x
            ys.append(x+b*memory)
    elif kind == 'history':
        keys, values = [], []
        for x in xs:
            keys.append(a*x)
            values.append(b*tanh(x))
            logits = [x*k for k in keys]
            peak = max(logits)
            weights = [exp(v-peak) for v in logits]
            ys.append(x+sum(w*v for w,v in zip(weights,values))/sum(weights))
    elif kind == 'point':
        ys = [x+b*tanh(a*x) for x in xs]
    else:
        raise ValueError(kind)
    return ys


def model(xs, blocks, keep):
    for i in keep:
        xs = apply_block(xs,blocks[i])
    return xs


def mismatch(cases, teacher, blocks, keep):
    squares = []
    for xs,reference in zip(cases,teacher,strict=True):
        got = model(xs,blocks,keep)
        squares.extend((x-y)**2 for x,y in zip(got,reference,strict=True))
    return sum(squares)/len(squares)


def experiment(data, capacity, length):
    if length<1 or capacity<0:
        raise ValueError('部署长度须为正，预算须非负')
    blocks = data['blocks']
    all_ids = range(len(blocks))
    teacher = {name:[model(xs,blocks,all_ids) for xs in data[name]] for name in ('calibration','validation')}
    def error(name,keep):
        return mismatch(data[name],teacher[name],blocks,keep)
    single = [error('calibration',[j for j in all_ids if j!=i]) for i in all_ids]
    cost = {'state':1,'history':2*length,'point':0}
    rows = []
    for keep in combinations(all_ids,4):
        slots = sum(cost[blocks[i][0]] for i in keep)
        dropped = [i for i in all_ids if i not in keep]
        rows.append(dict(keep=list(keep),slots=slots,feasible=slots<=capacity,proxy=sum(single[i] for i in dropped),
                         joint_calibration_mse=error('calibration',keep),validation_mse=error('validation',keep)))
    feasible = [r for r in rows if r['feasible']]
    winners = {k:min(feasible,key=lambda r:r[k])['keep'] if feasible else None for k in ('proxy','joint_calibration_mse')}
    return dict(length=length,capacity=capacity,single_block_mse=single,rows=rows,winners=winners)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--length',type=int,default=8)
    parser.add_argument('--capacity',type=int,default=18)
    args = parser.parse_args()
    data = json.loads((HERE/'strips.json').read_bytes())
    print(json.dumps(experiment(data,args.capacity,args.length),indent=2))
