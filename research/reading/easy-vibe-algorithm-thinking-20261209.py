"""Small independent examples for translation notes. Does not run the upstream demos."""
from itertools import combinations_with_replacement
import json
from pathlib import Path


def searches(n, target):
    lo, hi = 1, n
    steps = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        steps += 1
        if target == mid:
            break
        if target < mid:
            hi = mid - 1
        else:
            lo = mid + 1
    return steps


def split_cost(values, pick_middle):
    if len(values) < 2:
        return 0
    pivot = values[len(values) // 2 if pick_middle else 0]
    # Count one abstract three-way comparison per nonpivot, all keys distinct.
    left = [v for v in values if v < pivot]
    right = [v for v in values if v > pivot]
    return len(values)-1 + split_cost(left, pick_middle) + split_cost(right, pick_middle)


def change(total):
    coins = (1,3,4)
    left = total
    greedy = []
    while left:
        coin = max(x for x in coins if x <= left)
        greedy.append(coin)
        left -= coin
    best = next(t for n in range(1, total+1)
                for t in combinations_with_replacement(coins, n) if sum(t) == total)
    return dict(amount=total,greedy=greedy,shortest=best)


if __name__ == '__main__':
    sizes = [100,1000,10**6,10**9,10**12]
    counts = [searches(n,n) for n in sizes]
    assert counts == [7,10,20,30,40]
    assert [searches(n,(n+1)//2) for n in sizes] == [1]*5
    assert max(searches(100,i) for i in range(0,102)) == 7
    pivots = {label:split_cost(range(15),mid) for label,mid in [('first',False),('middle',True)]}
    assert pivots == dict(first=105,middle=34)
    results = [change(i) for i in range(1,13)]
    failures = [r['amount'] for r in results if len(r['greedy']) != len(r['shortest'])]
    assert failures == [6,10]
    assert next(r for r in results if r['amount']==6)['shortest'] == (3,3)
    result = dict(scope='authored operation counts, distinct keys, no timing or upstream execution',
                  search_rightmost=dict(zip(sizes,counts)),search_middle=1,max_100_with_outer_misses=7,
                  sorted_15_pivot_comparisons=pivots,coins=[1,3,4],unlimited=True,
                  exhaustive_combinations_by_increasing_length=results,greedy_longer=failures)
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(counts,pivots,failures)
