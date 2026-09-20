"""Independent standard-library scalar arithmetic; no torch/mechanisms imports."""
import copy
import math


def values_from_fixture(f):
    return {k: copy.deepcopy(f[k]) for k in ('X', 'a', 'B', 'C', 'initial_state')} | {
        'write_gain': copy.deepcopy(f['parameters']['write_gain'])}


def scalar_run(v, doc, valid, initial_doc, cache=None, end=None):
    batch = len(v['X'])
    T = len(v['a'][0])
    H = len(v['write_gain'])
    N = len(v['write_gain'][0])
    P = len(v['initial_state'][0][0])
    c = copy.deepcopy(cache) if cache is not None else {
        'state': copy.deepcopy(v['initial_state']), 'current_doc': list(initial_doc),
        'seen_docs': [[d] for d in initial_doc], 'counts': [0]*batch, 'cursor': 0}
    stop = T if end is None else end
    start = c['cursor']
    ys = []
    for b in range(batch):
        row = []
        for t in range(start, stop):
            output = [[0.0 for _ in range(P)] for _ in range(H)]
            if valid[b][t]:
                d = doc[b][t]
                if d != c['current_doc'][b]:
                    if d in c['seen_docs'][b]:
                        raise ValueError('repeated old document')
                    c['state'][b] = [[[0.0 for _ in range(N)] for _ in range(P)] for _ in range(H)]
                    c['current_doc'][b] = d
                    c['seen_docs'][b].append(d)
                    c['counts'][b] = 0
                for h in range(H):
                    for p in range(P):
                        for n in range(N):
                            old = c['state'][b][h][p][n]
                            retained = v['a'][b][t][h] * old
                            written = v['X'][b][t][h][p] * v['B'][b][t][h][n] * v['write_gain'][h][n]
                            c['state'][b][h][p][n] = retained + written
                        output[h][p] = sum(c['state'][b][h][p][n] * v['C'][b][t][h][n] for n in range(N))
                c['counts'][b] += 1
            row.append(output)
        ys.append(row)
    c['cursor'] = stop
    return ys, c


def scalar_objective(y, valid, start=0):
    H, P = len(y[0][0]), len(y[0][0][0])
    total, count = 0.0, 0
    for b, row in enumerate(y):
        for local, heads in enumerate(row):
            t = start+local
            if not valid[b][t]:
                continue
            count += 1
            for h, value in enumerate(heads):
                for p, number in enumerate(value):
                    target = (1+2*b-t+h-2*p)/10
                    total += 0.5*(number-target)**2
    if count == 0:
        raise ValueError('no valid objective positions')
    return total/(count*H*P)


def paths(value, prefix=()):
    if isinstance(value, list):
        for i, child in enumerate(value):
            yield from paths(child, prefix+(i,))
    else:
        yield prefix


def get(value, path):
    for i in path:
        value = value[i]
    return value


def put(value, path, number):
    for i in path[:-1]:
        value = value[i]
    value[path[-1]] = number


def finite_differences(v, doc, valid, initial_doc, step=1e-6):
    results = {}
    scratch = copy.deepcopy(v)
    for name, array in v.items():
        out = copy.deepcopy(array)
        for coordinate in paths(array):
            original = get(array, coordinate)
            put(scratch[name], coordinate, original+step)
            plus = scalar_objective(scalar_run(scratch, doc, valid, initial_doc)[0], valid)
            put(scratch[name], coordinate, original-step)
            minus = scalar_objective(scalar_run(scratch, doc, valid, initial_doc)[0], valid)
            put(scratch[name], coordinate, original)
            put(out, coordinate, (plus-minus)/(2*step))
        results[name] = out
    return results


def max_difference(a, b):
    if isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b):
            raise ValueError('comparison shape mismatch')
        return max((max_difference(x, y) for x, y in zip(a, b)), default=0.0)
    if not math.isfinite(a) or not math.isfinite(b):
        raise ValueError('non-finite comparison')
    return abs(a-b)
