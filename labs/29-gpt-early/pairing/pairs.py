"""Define the entire contrast set before inspecting the saved predictors."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'mod7'
SEEDS = (11, 23, 37, 53, 71)
SIDES = ('A', 'B', 'Ar', 'Br')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(data):
    return (json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True, allow_nan=False)+'\n').encode()


def f(task, x):
    return (task[0]*x+task[1]) % 7


def prompt(task, u, v, q):
    return [u, 7+f(task, u), v, 7+f(task, v), q]


def groups(spec):
    # Ascending task pair, ascending support pair, then query. Never select by a model score.
    tasks = sorted(tuple(t) for t in spec['test'])
    for a, b in combinations(tasks, 2):
        for u, v in combinations(range(7), 2):
            if (f(a,u),f(a,v)) != (f(b,v),f(b,u)):
                continue
            for q in range(7):
                if q not in (u,v):
                    yield dict(rules=[a,b], support=[u,v], query=q, targets=[f(a,q),f(b,q)],
                               ids=[prompt(t,i,j,q) for i,j in ((u,v),(v,u)) for t in (a,b)])


def inventory():
    plan = BASE/'frozen/plan.json'
    order = BASE/'frozen/order.json'
    spec = read(plan)
    assert sha(plan) == '126f01360a89fb14703d7963f5ce29fd8095da4febaa244a88ef9d2bfd60ae06'
    assert sha(order) == spec['order_sha256']
    assert list(SEEDS) == spec['seeds']
    rows = list(groups(spec))
    assert len(rows) == 45
    assert len({tuple(k) for r in rows for k in r['ids']}) == 180
    assert sum(r['targets'][0] == r['targets'][1] for r in rows) == 9
    # A repeated support shape is not a repeated task or an identical prompt.
    shapes = Counter()
    training = set()
    for batch in read(order):
        for task,q,xs in batch:
            if len(xs)==2:
                shapes[(*sorted(xs),q)] += 1
                training.add(tuple(prompt(spec['train'][task],*xs,q)))
    assert not any(tuple(k) in training for r in rows for k in r['ids'])
    for row in rows:
        row['train_shape_uses'] = shapes[(*row['support'],row['query'])]
        row['original_support'] = sorted(spec['support_by_query'][row['query']][:2]) == row['support']
        assert (row['train_shape_uses'] == 0) == row['original_support']
    return dict(plan=sha(plan),order=sha(order),groups_sha256=sha256(encode(rows)).hexdigest(),
                group_count=len(rows),additional_groups=sum(not r['original_support'] for r in rows),
                original_support_ids=[i+1 for i,r in enumerate(rows) if r['original_support']],
                rules=sorted({tuple(r['rules']) for r in rows}),seeds=SEEDS,order_in_group=SIDES)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    print(encode(inventory()).decode('utf8'),end='')
