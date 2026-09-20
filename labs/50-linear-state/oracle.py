"""Independent scalar arithmetic: no torch/NumPy or main-program imports."""
import copy
import math


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def mapped(row, mapping):
    if mapping == "positive":
        return row[:]
    return [x + 1 if x >= 0 else math.expm1(x) + 1 for x in row]


def linear(x, fixture, mapping="positive", epsilon=0.0):
    q, k, v = x["q"], x["k"], x["v"]
    B, T, C, M = len(q), len(q[0]), len(q[0][0]), len(v[0][0])
    output, final_S, final_z = [], [], []
    for b in range(B):
        rows = []
        for t in range(T):
            if not fixture["valid"][b][t]:
                rows.append([0.] * M)
                continue
            ix = [j for j in range(t+1) if fixture["valid"][b][j] and fixture["doc"][b][j] == fixture["doc"][b][t]]
            weights = [dot(mapped(q[b][t], mapping), mapped(k[b][j], mapping)) for j in ix]
            denominator = math.fsum(weights)
            if denominator <= 0 or not math.isfinite(denominator):
                raise ValueError("no positive finite key denominator")
            rows.append([math.fsum(w*v[b][j][m] for j, w in zip(ix, weights))/(denominator+epsilon) for m in range(M)])
        output.append(rows)
        times = [t for t in range(T) if fixture["valid"][b][t]]
        ix = [t for t in times if fixture["doc"][b][t] == fixture["doc"][b][times[-1]]] if times else []
        final_S.append([[math.fsum(mapped(k[b][j], mapping)[c]*v[b][j][m] for j in ix) for m in range(M)] for c in range(C)])
        final_z.append([math.fsum(mapped(k[b][j], mapping)[c] for j in ix) for c in range(C)])
    return output, {"S": final_S, "z": final_z}


def kda(x, fixture):
    q, k, v = x["q"], x["k"], x["v"]
    B, T, C, M = len(q), len(q[0]), len(q[0][0]), len(v[0][0])
    output, finals = [], []
    for b in range(B):
        S, current, rows = copy.deepcopy(x["initial"][b]), None, []
        for t in range(T):
            if not fixture["valid"][b][t]:
                rows.append([0.] * M)
                continue
            if current is not None and fixture["doc"][b][t] != current:
                S = [[0.] * M for _ in range(C)]
            current = fixture["doc"][b][t]
            qnorm, knorm = math.sqrt(dot(q[b][t], q[b][t])), math.sqrt(dot(k[b][t], k[b][t]))
            qt = [z/qnorm/math.sqrt(C) for z in q[b][t]]
            kt = [z/knorm for z in k[b][t]]
            decayed = [[math.exp(x["logalpha"][b][t][c])*S[c][m] for m in range(M)] for c in range(C)]
            errors = [v[b][t][m]-math.fsum(kt[c]*decayed[c][m] for c in range(C)) for m in range(M)]
            S = [[decayed[c][m]+x["beta"][b][t]*kt[c]*errors[m] for m in range(M)] for c in range(C)]
            rows.append([math.fsum(qt[c]*S[c][m] for c in range(C)) for m in range(M)])
        output.append(rows)
        finals.append(S)
    return output, {"S": finals}


def objective(output, valid):
    B, T, M = len(output), len(output[0]), len(output[0][0])
    return .5 * math.fsum((output[b][t][m]-(1+b-2*t+m)/10)**2
        for b in range(B) for t in range(T) if valid[b][t] for m in range(M)) / (sum(map(sum, valid))*M)


def leaves(value, prefix=()):
    for i, child in enumerate(value):
        if isinstance(child, list):
            yield from leaves(child, prefix+(i,))
        else:
            yield prefix+(i,)


def access(value, index):
    for i in index:
        value = value[i]
    return value


def assign(value, index, new):
    for i in index[:-1]:
        value = value[i]
    value[index[-1]] = new


def finite_differences(x, fixture, mode, mapping="positive", epsilon=0., h=1e-6):
    gradients = copy.deepcopy(x)
    work = copy.deepcopy(x)
    def score():
        o = linear(work, fixture, mapping, epsilon)[0] if mode == "linear" else kda(work, fixture)[0]
        return objective(o, fixture["valid"])
    for name, values in work.items():
        for ix in leaves(values):
            original = access(values, ix)
            assign(values, ix, original+h)
            plus = score()
            assign(values, ix, original-h)
            minus = score()
            assign(values, ix, original)
            assign(gradients[name], ix, (plus-minus)/(2*h))
    return gradients
