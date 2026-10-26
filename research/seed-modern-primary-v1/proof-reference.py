"""Finite mathematical reference, not the proposed full Lab159 implementation.

The policy accepts visible intervals/constraints only. The independent oracle
enumerates worlds without calling the shortcut or the policy. No dependencies.
"""
from functools import lru_cache
from itertools import product

INTERVALS = ((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))


def valid_public(intervals, marked, total_limit, marked_minimum):
    if not isinstance(intervals, tuple) or not 1 <= len(intervals) <= 6:
        raise ValueError('intervals must be a nonempty tuple of at most six')
    if any(not isinstance(x, tuple) or x not in INTERVALS or
           any(type(v) is not int for v in x) for x in intervals):
        raise ValueError('invalid interval')
    if not isinstance(marked, tuple) or len(marked) != len(intervals) or any(type(v) is not bool for v in marked):
        raise ValueError('invalid marking')
    if any(type(v) is not int or not 0 <= v <= 2 * len(intervals) for v in (total_limit, marked_minimum)):
        raise ValueError('invalid threshold')


def public_support(intervals, marked, total_limit, marked_minimum):
    valid_public(intervals, marked, total_limit, marked_minimum)
    lower = sum(x[0] for x in intervals)
    upper = sum(x[1] for x in intervals)
    marked_lower = sum(x[0] for x, m in zip(intervals, marked) if m)
    marked_upper = sum(x[1] for x, m in zip(intervals, marked) if m)
    if upper <= total_limit and marked_lower >= marked_minimum:
        return 'PASS'
    if marked_upper < marked_minimum or lower + max(0, marked_minimum - marked_lower) > total_limit:
        return 'FAIL'
    return 'UNRESOLVED'


def reveal(intervals, index, value):
    # Caller supplies the observation; the policy does not own the world.
    if type(index) is not int or not 0 <= index < len(intervals):
        raise ValueError('invalid index')
    if type(value) is not int or not intervals[index][0] <= value <= intervals[index][1]:
        raise ValueError('observation outside interval')
    return intervals[:index] + ((value, value),) + intervals[index + 1:]


@lru_cache(maxsize=None)
def minimax(intervals, marked, total_limit, marked_minimum):
    """Returns (worst-case depth, next index or None), using public state only."""
    if public_support(intervals, marked, total_limit, marked_minimum) != 'UNRESOLVED':
        return 0, None
    choices = []
    for i, (low, high) in enumerate(intervals):
        if low == high:
            continue
        depth = 1 + max(minimax(reveal(intervals, i, v), marked, total_limit, marked_minimum)[0]
                        for v in range(low, high + 1))
        choices.append((depth, i))
    return min(choices)


def enumerate_worlds(intervals):
    return tuple(product(*(range(low, high + 1) for low, high in intervals)))


def oracle_labels(worlds, marked, total_limit, marked_minimum):
    # Independent from the bounds formula: explicitly evaluate each world.
    return tuple(sum(w) <= total_limit and sum(v for i, v in enumerate(w) if marked[i]) >= marked_minimum
                 for w in worlds)


def oracle_support(worlds, marked, total_limit, marked_minimum):
    labels = oracle_labels(worlds, marked, total_limit, marked_minimum)
    if not labels:
        raise ValueError('empty belief set')
    return 'PASS' if all(labels) else 'FAIL' if not any(labels) else 'UNRESOLVED'


@lru_cache(maxsize=None)
def oracle_tree(worlds, labels):
    """Brute decision-tree search over world partitions, no interval shortcut."""
    if all(labels) or not any(labels):
        return 0, None
    choices = []
    for i in range(len(worlds[0])):
        outcomes = sorted({w[i] for w in worlds})
        if len(outcomes) < 2:
            continue
        children = []
        for value in outcomes:
            selected = [(w, label) for w, label in zip(worlds, labels) if w[i] == value]
            children.append(oracle_tree(tuple(x[0] for x in selected), tuple(x[1] for x in selected))[0])
        choices.append((1 + max(children), i))
    return min(choices)


def run_reference(intervals, marked, total_limit, marked_minimum, world, budget):
    """Small causal harness; no neural tokens, persistent recovery or task IDs."""
    valid_public(intervals, marked, total_limit, marked_minimum)
    if type(budget) is not int or budget < 0:
        raise ValueError('invalid query budget')
    if (not isinstance(world, tuple) or len(world) != len(intervals) or
        any(type(v) is not int or not low <= v <= high for v, (low, high) in zip(world, intervals))):
        raise ValueError('incompatible world')
    initial = intervals
    observations = []
    while True:
        support = public_support(intervals, marked, total_limit, marked_minimum)
        if support != 'UNRESOLVED':
            answer = support
            break
        if len(observations) == budget:
            answer = 'UNKNOWN'
            break
        depth, index = minimax(intervals, marked, total_limit, marked_minimum)
        # Environment alone reads the hidden value after the public choice.
        value = world[index]
        observations.append({'index': index, 'value': value, 'depth_before': depth,
                             'source': 'environment', 'policy_source': 'analytic_reference'})
        intervals = reveal(intervals, index, value)
    # Rebuild the belief set by filtering initial worlds, not by calling reveal.
    compatible = tuple(w for w in enumerate_worlds(initial)
                       if all(w[o['index']] == o['value'] for o in observations))
    independent = oracle_support(compatible, marked, total_limit, marked_minimum)
    truth = oracle_labels((world,), marked, total_limit, marked_minimum)[0]
    correct = answer == ('PASS' if truth else 'FAIL')
    supported = answer == independent and independent != 'UNRESOLVED'
    return {'answer': answer, 'observations': observations, 'queries': len(observations),
            'truth_correct': correct, 'evidence_sufficient': supported,
            'remaining_worlds': len(compatible), 'independent_support': independent,
            'query_budget': budget, 'budget_compliant': len(observations) <= budget,
            'new_neural_calls': 0}
