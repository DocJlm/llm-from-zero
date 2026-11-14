"""Check the grid by visiting every scale at which a row or column could change."""
from fractions import Fraction
import json
from run import CASES, LIMITS, plan


def boundary_oracle(h, w, cap):
    budget = min(cap, max(256, (h//16)*(w//16)))
    scales = {Fraction(i, dimension) for dimension in (h,w) for i in range(1,budget+1)}
    for scale in sorted(scales):
        rows = -(-(scale*h).numerator // (scale*h).denominator)
        columns = -(-(scale*w).numerator // (scale*w).denominator)
        if rows*columns > budget:
            break
        result = rows,columns
    return result


if __name__ == '__main__':
    checked = []
    for name,(h,w) in CASES.items():
        for cap in LIMITS:
            row = plan(h,w,cap)
            assert (row['rows'],row['columns']) == boundary_oracle(h,w,cap)
            assert 0 < row['valid'] <= row['budget'] <= cap
            assert row['valid']+row['padding'] == cap
            checked.append(dict(case=name, **row))
    print(json.dumps(checked,indent=2))
