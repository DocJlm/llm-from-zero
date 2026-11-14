"""Compare masked and physically narrowed paths, then finite-difference the recovery gradient."""
import json
from itertools import combinations
from math import isclose
from run import ROOT, evaluate, experiment, fit_step, hidden, probabilities, project

d = json.loads((ROOT/'labels.json').read_bytes())
up,down = d['up'],d['down']
cases = [*d['recovery'],*d['validation'],*d['calibration']['horizontal'],*d['calibration']['vertical']]
assert len({tuple(x) for x in cases}) == len(cases)
targets = [probabilities(project(down,hidden(up,x))) for x in d['recovery']]
result = experiment(d)
assert result['calibration']['horizontal']['keep'] != result['calibration']['vertical']['keep']
assert len(result['candidates']) == 6
for keep in combinations(range(4),2):
    u = [up[j] for j in keep]
    v = [[row[j] for j in keep] for row in down]
    for x in cases:
        dense = hidden(up,x)
        masked = [value if j in keep else 0 for j,value in enumerate(dense)]
        assert project(down,masked) == project(v,hidden(u,x))
    fitted = fit_step(u,v,d['recovery'],targets,d['learning_rate'])
    delta = 1e-5
    for i in range(len(v)):
        for j in range(len(u)):
            probe = [r.copy() for r in v]
            probe[i][j] += delta
            hi = evaluate(u,probe,d['recovery'],targets)
            probe[i][j] -= 2*delta
            lo = evaluate(u,probe,d['recovery'],targets)
            slope = (hi-lo)/(2*delta)
            assert isclose(v[i][j]-d['learning_rate']*slope,fitted[i][j],abs_tol=1e-9)
    row = next(r for r in result['candidates'] if r['keep']==list(keep))
    assert row['recovery_kl_after'] < row['recovery_kl_before']
print(f'{len(cases)*6} mask/slice checks, 36 output-gradient checks, 6 recovery steps')
