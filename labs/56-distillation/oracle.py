"""Independent scalar forward and finite differences: Python standard library only."""
import math

SHAPES = [('W_in', 20), ('b_hidden', 4), ('W_out', 8), ('b_out', 2)]


def split(flat):
    if len(flat) != 34 or not all(math.isfinite(v) for v in flat):
        raise ValueError('Expected 34 finite scalars')
    offset, result = 0, {}
    for name, n in SHAPES:
        result[name] = flat[offset:offset + n]
        offset += n
    return result


def softmax(z):
    e = [math.exp(v - max(z)) for v in z]
    return [v / math.fsum(e) for v in e]


def logsoftmax(z):
    peak = max(z)
    normalizer = peak + math.log(math.fsum(math.exp(v - peak) for v in z))
    return [v - normalizer for v in z]


def predict(flat, x):
    p = split(flat)
    if len(x) != 6 or any(len(row) != 5 for row in x):
        raise ValueError('Expected [6,5] scalar features')
    result = []
    for row in x:
        hidden = [math.tanh(math.fsum(row[i] * p['W_in'][i * 4 + j] for i in range(5))
                            + p['b_hidden'][j]) for j in range(4)]
        result.append([math.fsum(hidden[j] * p['W_out'][j * 2 + k] for j in range(4))
                       + p['b_out'][k] for k in range(2)])
    return result


def joint(probabilities, prompt):
    root, a, b = probabilities[3 * prompt:3 * prompt + 3]
    return [root[0] * a[0], root[0] * a[1], root[1] * b[0], root[1] * b[1]]


def beam(probabilities, prompt, width):
    if width not in (1, 2):
        raise ValueError('This two-event mechanism accepts widths 1 or 2')
    states = [((), 1.)]
    for step in range(2):
        next_states = []
        for tokens, mass in states:
            row = 3 * prompt if step == 0 else 3 * prompt + 1 + tokens[0]
            next_states.extend((tokens + (token,), mass * probabilities[row][token]) for token in (0, 1))
        states = sorted(next_states, key=lambda s: (-s[1], s[0]))[:width]
    return states


def prepare_measure(flat, x, fixture):
    probs = [softmax(z) for z in predict(flat, x)]
    visits, trajectories = [0] * 6, []
    for prompt, tapes in enumerate(fixture['sampler']['uniform_tapes']):
        for u1, u2 in tapes:
            if not 0 <= u1 < 1 or not 0 <= u2 < 1:
                raise ValueError('Tape outside [0,1)')
            base = 3 * prompt
            first = int(u1 >= probs[base][0])
            following = base + 1 + first
            second = int(u2 >= probs[following][0])
            visits[base] += 1
            visits[following] += 1
            trajectories.append((prompt, first, second))
    return {'root_A': [probs[0][0], probs[3][0]], 'visits': visits,
            'trajectories': trajectories, 'base_probabilities': probs}


def objective(flat, x, teacher, branch, measure):
    zs = predict(flat, x)
    logq = [logsoftmax(z) for z in zs]
    if branch == 'hard_teacher_mode':
        return -(logq[0][1] + logq[2][1] + logq[3][0] + logq[4][0]) / 4
    if branch in ('fixed_soft_CE_T2_scaled', 'fixed_CE_T2_unscaled'):
        total = 0.
        for row in (0, 1, 3, 5):
            p = softmax([math.log(v) / 2 for v in teacher[row]])
            lq = logsoftmax([z / 2 for z in zs[row]])
            total -= math.fsum(pi * qi for pi, qi in zip(p, lq))
        return total / 4 * (4 if branch == 'fixed_soft_CE_T2_scaled' else 1)
    is_ce = branch in ('fixed_CE_T1', 'expected_full_CE', 'expected_stop_CE')
    d = [math.fsum(p * (-q if is_ce else math.log(p) - q) for p, q in zip(ps, lqs))
         for ps, lqs in zip(teacher, logq)]
    if branch in ('fixed_forward_KL_T1', 'fixed_CE_T1'):
        return math.fsum(d[i] for i in (0, 1, 3, 5)) / 4
    if branch == 'sampled_stop_forward_KL':
        return math.fsum(n * value for n, value in zip(measure['visits'], d)) / 12
    if branch not in ('expected_stop_forward_KL', 'expected_full_forward_KL', 'expected_full_CE', 'expected_stop_CE'):
        raise ValueError('Unknown objective')
    full = branch in ('expected_full_forward_KL', 'expected_full_CE')
    weights = [math.exp(logq[i][0]) for i in (0, 3)] if full else measure['root_A']
    return math.fsum(d[3 * i] + w * d[3 * i + 1] + (1 - w) * d[3 * i + 2]
                     for i, w in enumerate(weights)) / 4


def finite_differences(flat, x, teacher, branch, measure, step=1e-6):
    pg, xg = [], [[0.] * 5 for _ in range(6)]
    for i in range(34):
        a, b = flat.copy(), flat.copy()
        a[i] += step
        b[i] -= step
        pg.append((objective(a, x, teacher, branch, measure) - objective(b, x, teacher, branch, measure)) / (2 * step))
    for i in range(6):
        for j in range(5):
            a, b = [row.copy() for row in x], [row.copy() for row in x]
            a[i][j] += step
            b[i][j] -= step
            xg[i][j] = (objective(flat, a, teacher, branch, measure) - objective(flat, b, teacher, branch, measure)) / (2 * step)
    return pg, xg


def joint_metrics(flat, x, teacher):
    probs = [softmax(z) for z in predict(flat, x)]
    per_prompt = []
    for prompt in range(2):
        p, q = joint(teacher, prompt), joint(probs, prompt)
        per_prompt.append({'teacher_joint': p, 'student_joint': q,
                           'forward_KL': math.fsum(a * math.log(a / b) for a, b in zip(p, q)),
                           'reverse_KL': math.fsum(b * math.log(b / a) for a, b in zip(p, q)),
                           'TV': .5 * math.fsum(abs(a - b) for a, b in zip(p, q))})
    return {'per_prompt': per_prompt,
            'prompt_mean': {key: math.fsum(r[key] for r in per_prompt) / 2 for key in ('forward_KL', 'reverse_KL', 'TV')},
            'scope': 'Full two-step joint distributions of this author table; not human language quality'}
