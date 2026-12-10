"""Recompute the saved gradients with scalar math and finite differences. No third-party packages."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / "plan.json"
EPS = 1e-5


def contributions(plan, mask, objective):
    counts = [sum(row) for row in mask]
    total = sum(counts)
    active = sum(n > 0 for n in counts)
    for xs, ys, keep, n in zip(plan["inputs"], plan["labels"], mask, counts, strict=True):
        if n:
            divisor = {"token_mean": total, "micro_mean": n * active, "sum_micro_means": n}[objective]
            for x, y, included in zip(xs, ys, keep, strict=True):
                if included:
                    yield x, y, 1 / divisor


def oracle(plan, mask, objective):
    w, v = plan["first_weight"], plan["second_weight"]
    dw = [[0.0 for _ in row] for row in w]
    dv = [[0.0 for _ in row] for row in v]
    loss = 0.0
    for x, target, coefficient in contributions(plan, mask, objective):
        h = [math.tanh(sum(xi * wij for xi, wij in zip(x, column))) for column in zip(*w)]
        scores = [sum(hj * vjk for hj, vjk in zip(h, column)) for column in zip(*v)]
        largest = max(scores)
        exp = [math.exp(z-largest) for z in scores]
        mass = sum(exp)
        loss += coefficient * (largest + math.log(mass) - scores[target])
        dlogits = [coefficient * (e/mass - (k == target)) for k, e in enumerate(exp)]
        for j, hidden in enumerate(h):
            for k, dz in enumerate(dlogits):
                dv[j][k] += hidden * dz
            dh = (1-hidden**2) * sum(dz * vjk for dz, vjk in zip(dlogits, v[j]))
            for i, xi in enumerate(x):
                dw[i][j] += xi * dh
    return loss, [dw, dv]


def check_differences(plan, mask, objective, gradients):
    changed = deepcopy(plan)
    errors = []
    for name, stage in zip(("first_weight", "second_weight"), gradients, strict=True):
        for i, row in enumerate(stage):
            for j, derivative in enumerate(row):
                initial = plan[name][i][j]
                changed[name][i][j] = initial + EPS
                plus = oracle(changed, mask, objective)[0]
                changed[name][i][j] = initial - EPS
                minus = oracle(changed, mask, objective)[0]
                changed[name][i][j] = initial
                errors.append(abs((plus-minus)/(2*EPS) - derivative))
    return errors


def verify(path, plan):
    data = json.loads(path.read_bytes())
    assert data["plan_sha256"] == sha256(PLAN.read_bytes()).hexdigest()
    assert data["boundary_shape"]==[1,2,3] and data["payload_bytes_per_message"]==48 and data["frame_bytes"]==50
    runs = {(r["mask"],r["schedule"],r["objective"]): r for r in data["runs"]}
    assert len(runs) == len(data["runs"]) == 12
    errors, fd = [], []
    for name, mask in plan["masks"].items():
        for objective in plan["objectives"]:
            value, grads = oracle(plan, mask, objective)
            fd.extend(check_differences(plan, mask, objective, grads))
            for schedule, queues in plan["schedule"].items():
                run = runs[name,schedule,objective]
                assert len(run["contributions"])==len(mask)
                assert all(value==0 for value,m in zip(run["contributions"],mask,strict=True) if not any(m))
                assert math.isclose(sum(run["contributions"]),value,rel_tol=0,abs_tol=2e-14)
                assert math.isclose(run["backprop_objective"], value, rel_tol=0, abs_tol=2e-14)
                expected_log = value / sum(any(m) for m in mask) if objective=="sum_micro_means" else value
                assert math.isclose(run["logged_mean"], expected_log, abs_tol=2e-14, rel_tol=0)
                for rank,(stage,sequence,expected) in enumerate(zip(run["stages"],queues,grads,strict=True)):
                    assert stage["rank"] == rank and "".join(e[0] for e in stage["events"]) == sequence
                    for action in "FB":
                        assert [int(e[1:]) for e in stage["events"] if e[0]==action] == [0,1,2,3]
                    outstanding = peak = 0
                    for action in sequence:
                        outstanding += 1 if action=="F" else -1
                        peak = max(peak,outstanding)
                    assert stage["peak"] == peak and outstanding == 0
                    assert stage["sent_payload_bytes"] == stage["received_payload_bytes"] == 192
                    for a,b in zip(stage["gradient"],expected,strict=True):
                        errors.extend(abs(x-y) for x,y in zip(a,b,strict=True))
    assert len(errors)==144 and len(fd)==72 and max(errors)<2e-14 and max(fd)<1e-8
    return {"runs":len(runs),"compared_gradients":len(errors),"max_gradient_error":max(errors),
            "finite_differences":len(fd),"max_finite_difference_error":max(fd)}


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Run without -O to enable the checks")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path,nargs="?",default=HERE/"results.json")
    args=p.parse_args()
    print(json.dumps(verify(args.report,json.loads(PLAN.read_bytes())),indent=2))
