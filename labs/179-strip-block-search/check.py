"""Check each candidate by consuming one input position at a time and counting stored numbers."""
from itertools import combinations
import json
from math import exp, isclose, tanh
from run import HERE, experiment, model


def stream(xs, blocks, keep):
    state = {i:[0.] for i in keep if blocks[i][0]=='state'}
    history = {i:[] for i in keep if blocks[i][0]=='history'}
    outputs = []
    for x in xs:
        for i in keep:
            kind,a,b = blocks[i]
            if kind=='point':
                x += b*tanh(a*x)
            elif kind=='state':
                state[i][0] = a*state[i][0]+x
                x += b*state[i][0]
            else:
                history[i].append((a*x,b*tanh(x)))
                weights = [exp(x*k) for k,v in history[i]]
                x += sum(w*v for w,(_,v) in zip(weights,history[i]))/sum(weights)
        outputs.append(x)
    slots = sum(len(v) for v in state.values())+sum(len(pair) for past in history.values() for pair in past)
    return outputs,slots


def verify(data):
    blocks = data['blocks']
    all_ids = list(range(len(blocks)))
    kept = list(combinations(all_ids,4))
    scenarios = []
    for length in (4,8,16):
        for budget in (0,2,9,10,17,18,33,34):
            r=experiment(data,budget,length)
            feasible=[]
            for keep,row in zip(kept,r['rows'],strict=True):
                assert row['keep']==list(keep)
                _,slots=stream([.1]*length,blocks,keep)
                assert slots==row['slots'] and row['feasible']==(slots<=budget)
                if row['feasible']:
                    feasible.append(row)
                for split in ('calibration','validation'):
                    squares=[]
                    for xs in data[split]:
                        pred,_=stream(xs,blocks,keep)
                        ref,_=stream(xs,blocks,all_ids)
                        assert all(isclose(a,b,abs_tol=1e-12) for a,b in zip(pred,model(xs,blocks,keep),strict=True))
                        squares.extend((x-y)**2 for x,y in zip(pred,ref,strict=True))
                    key='joint_calibration_mse' if split=='calibration' else 'validation_mse'
                    assert isclose(sum(squares)/len(squares),row[key],abs_tol=1e-12)
            for key,chosen in r['winners'].items():
                assert chosen==(min(feasible,key=lambda row:row[key])['keep'] if feasible else None)
            scenarios.append(dict(length=length,capacity=budget,feasible=len(feasible),winners=r['winners']))
    assert any(s['winners']['proxy']!=s['winners']['joint_calibration_mse'] for s in scenarios)
    return scenarios


if __name__=='__main__':
    print(json.dumps(verify(json.loads((HERE/'strips.json').read_bytes())),indent=2))
