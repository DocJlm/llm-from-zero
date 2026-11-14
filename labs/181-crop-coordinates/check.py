"""Independently compose each transform backwards and check target membership."""
from fractions import Fraction as F
import json

from run import HERE, evaluate


def inverse_interval(low, high, windows, axis, pixels):
    low, high = F(low, pixels), F(high, pixels)
    for window in windows:
        start = F(window[axis], 1000)
        span = F(window[axis+2] - window[axis], 1000)
        low, high = (low-start)/span, (high-start)/span
    return low*1000, high*1000


def check():
    plans = json.loads((HERE/'plans.json').read_bytes())
    result = evaluate(plans)
    checked = 0
    for plan, row in zip(plans, result['plans'], strict=True):
        for attempt, got in zip(plan['attempts'], row['points'], strict=True):
            included = True
            for axis, name in enumerate(('x', 'y')):
                fraction = F(attempt['point'][axis], 1000)
                for window in reversed(attempt['windows']):
                    fraction = (window[axis] + (window[axis+2]-window[axis])*fraction)/1000
                assert fraction*plan['size'][axis] == F(got[name])
                bounds = inverse_interval(plan['target'][axis], plan['target'][axis+2],
                                          attempt['windows'], axis, plan['size'][axis])
                included &= bounds[0] <= attempt['point'][axis] < bounds[1]
            assert included == got['inside']
            checked += 1
    assert checked == 16
    assert result['plans'][0]['points'][3] == dict(x='630', y='180', inside=False)
    print('Verified', checked, 'points with reverse composition and local target bounds')


if __name__ == '__main__':
    check()
