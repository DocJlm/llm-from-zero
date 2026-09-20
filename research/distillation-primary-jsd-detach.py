"""First-logit-gradient cancellation does not imply Hessian equivalence.

Original fixed 3-event example. No framework imports or upstream execution.
The existing preregistered 21-check fixture is not modified by this supplement.
"""
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/distillation-primary-jsd-detach.json'
P = [0.7, 0.2, 0.1]
Z = [math.log(v) for v in [0.2, 0.3, 0.5]]
BETA = 0.5
STEP = 1e-6
TOL = 1e-8


def softmax(z):
    e = [math.exp(x - max(z)) for x in z]
    return [x / sum(e) for x in e]


def mixture(q):
    return [BETA * p + (1 - BETA) * s for p, s in zip(P, q)]


def gradients(z, fixed_m=None):
    q = softmax(z)
    m = mixture(q) if fixed_m is None else fixed_m
    prob_grad = [(1 - BETA) * math.log(s / t) for s, t in zip(q, m)]
    if fixed_m is not None:
        prob_grad = [g + 1 - BETA for g in prob_grad]
    mean = sum(s * g for s, g in zip(q, prob_grad))
    logit_grad = [s * (g - mean) for s, g in zip(q, prob_grad)]
    return prob_grad, logit_grad


def hessian_fd(fixed_m=None):
    result = [[0.0] * len(Z) for _ in Z]
    for j in range(len(Z)):
        plus, minus = Z.copy(), Z.copy()
        plus[j] += STEP
        minus[j] -= STEP
        gp = gradients(plus, fixed_m)[1]
        gm = gradients(minus, fixed_m)[1]
        for i in range(len(Z)):
            result[i][j] = (gp[i] - gm[i]) / (2 * STEP)
    return result


def main():
    q = softmax(Z)
    m = mixture(q)
    full_prob, full_logit = gradients(Z)
    stopped_prob, stopped_logit = gradients(Z, m)
    full_h, stopped_h = hessian_fd(), hessian_fd(m)
    jac = [[q[i] * ((1.0 if i == j else 0.0) - q[j])
            for j in range(len(q))] for i in range(len(q))]
    expected_difference = [[-(1 - BETA) ** 2 * sum(
        jac[k][i] * jac[k][j] / m[k] for k in range(len(q)))
        for j in range(len(q))] for i in range(len(q))]
    actual_difference = [[full_h[i][j] - stopped_h[i][j]
                          for j in range(len(q))] for i in range(len(q))]
    h_error = max(abs(actual_difference[i][j] - expected_difference[i][j])
                  for i in range(len(q)) for j in range(len(q)))
    checks = [
        {'name': 'probability_gradient_differs_by_same_constant',
         'passed': all(abs(b - a - (1 - BETA)) < TOL
                       for a, b in zip(full_prob, stopped_prob))},
        {'name': 'full_softmax_first_logit_gradient_matches',
         'passed': max(abs(a - b) for a, b in zip(full_logit, stopped_logit)) < TOL},
        {'name': 'nine_hessian_entries_match_chain_rule_difference',
         'passed': h_error < TOL, 'max_error': h_error},
        {'name': 'hessian_difference_is_not_zero',
         'passed': max(abs(x) for row in actual_difference for x in row) > 0.01},
    ]
    assert all(c['passed'] for c in checks)
    payload = {
        'schema': 'distillation-primary-jsd-detach-v1', 'passed': True,
        'check_count': len(checks), 'checks': checks,
        'fixture': {'P': P, 'Q': q, 'beta': BETA, 'step': STEP, 'tolerance': TOL},
        'probability_gradient': {'full': full_prob, 'stopped_m': stopped_prob},
        'logit_gradient': {'full': full_logit, 'stopped_m': stopped_logit},
        'hessian': {'full': full_h, 'stopped_m': stopped_h,
                    'difference': actual_difference,
                    'expected_difference': expected_difference},
        'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope': 'Standard-library first-gradient formulas and finite differences of gradient fields. Both KL terms, exact mixture weights, fixed teacher and complete softmax. No autograd framework or real models.',
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Refuse to replace changed supplement'
    else:
        OUT.write_text(encoded, encoding='utf-8')
    print(json.dumps({'passed': True, 'checks': len(checks),
                      'hessian_difference_max_error': h_error}))


if __name__ == '__main__':
    main()
