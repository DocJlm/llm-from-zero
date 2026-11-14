"""Map nested crop coordinates to the original plan, then score the submitted points."""
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = 1000


def project(box, u, v):
    left, top, right, bottom = box
    return (left + (right-left)*Fraction(u, UNIT), top + (bottom-top)*Fraction(v, UNIT))


def submit(size, attempt):
    box = (0, 0, *size)
    for left, top, right, bottom in attempt['windows']:
        if not (0 <= left < right <= UNIT and 0 <= top < bottom <= UNIT):
            raise ValueError('crop must have positive area inside its parent')
        box = (*project(box, left, top), *project(box, right, bottom))
    return project(box, *attempt['point'])


def evaluate(plans):
    rows = []
    for plan in plans:
        left, top, right, bottom = plan['target']
        points = []
        for attempt in plan['attempts']:
            x, y = submit(plan['size'], attempt)
            points.append(dict(x=str(x), y=str(y), inside=left <= x < right and top <= y < bottom))
        hit = sum(p['inside'] for p in points)
        rows.append(dict(name=plan['name'], points=points, hits=hit, mean=str(Fraction(hit, len(points)))))
    mean = sum(Fraction(r['mean']) for r in rows)/len(rows)
    oracle = Fraction(sum(r['hits'] > 0 for r in rows), len(rows))
    return dict(plans=rows, mean_per_plan=str(mean), any_of_four=str(oracle))


if __name__ == '__main__':
    print(json.dumps(evaluate(json.loads((HERE/'plans.json').read_bytes())), ensure_ascii=False, indent=2))
