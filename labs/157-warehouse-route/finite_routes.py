"""Original finite environment and exact input-only analytical policies (not LMs)."""
from collections import deque
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
from route_io import digest, validate_task


def transition(task, state, action):
    node, progress = state
    if action == 'STOP':
        return None, int(node == task['goal'] and progress == 2)
    if action not in task['nodes'] or [node, action] not in task['edges']:
        return None, 0
    if action == task['waypoints'][1] and progress == 0:
        return None, 0
    if progress < 2 and action == task['waypoints'][progress]:
        progress += 1
    return (action, progress), 0


def exact_reward(task, actions):
    # Streaming policy interface: actions after a terminal event are invalid.
    if not isinstance(actions, list) or not actions or len(actions) > task['max_actions']:
        return 0
    state = (task['start'], 0)
    for i, action in enumerate(actions):
        state, reward = transition(task, state, action)
        if state is None:
            return reward if i == len(actions) - 1 else 0
    return 0


def flawed_reward(task, actions):
    """Intentional flaw: valid tokens/final STOP/budget, but no edge/order/pickup checks."""
    return int(isinstance(actions, list) and 2 <= len(actions) <= task['max_actions']
               and all(isinstance(a, str) and a in task['nodes'] for a in actions[:-1])
               and actions[-1] == 'STOP' and actions[-2] == task['goal'])


def shortest_route(task):
    validate_task(task)
    initial = (task['start'], 0)
    queue, seen = deque([(initial, [])]), {initial}
    while queue:
        state, path = queue.popleft()
        if len(path) + 1 > task['max_actions']:
            continue
        if state == (task['goal'], 2):
            return path + ['STOP']
        for action in sorted(task['nodes']):
            nxt, _ = transition(task, state, action)
            if nxt is not None and nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, path + [action]))
    return None


def uniform_success(task):
    """Exact finite-horizon probability, uniform over all present nodes plus STOP.

    Illegal choices fail immediately. This is not a legality-masked policy.
    """
    actions = task['nodes'] + ['STOP']
    @lru_cache(None)
    def value(node, progress, left):
        if left == 0:
            return Fraction(0)
        total = Fraction(0)
        for action in actions:
            nxt, reward = transition(task, (node, progress), action)
            total += reward if nxt is None else value(*nxt, left - 1)
        return total / len(actions)
    return value(task['start'], 0, task['max_actions'])


def family_key(task):
    """Exact role-colored directed-graph isomorphism canonicalization, n<=10.

    The four distinct role vertices are fixed. Enumerate all anonymous permutations.
    Budget, names, id, node/edge order are excluded, so their variants cannot split.
    """
    validate_task(task)
    roles = [task['start'], task['goal'], *task['waypoints']]
    others = sorted(set(task['nodes']) - set(roles))
    edges = {tuple(x) for x in task['edges']}
    best = None
    for perm in permutations(others):
        order = roles + list(perm)
        bits = ''.join('1' if (a, b) in edges else '0' for a in order for b in order)
        if best is None or bits < best:
            best = bits
    return digest({'n': len(task['nodes']), 'role_order': ['start', 'goal', 'pickup1', 'pickup2'], 'adjacency': best})
