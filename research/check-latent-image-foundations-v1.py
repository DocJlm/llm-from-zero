"""Original finite arithmetic for LDM reading; no model, weights or dataset.

Run once for this evidence version. Existing evidence is never overwritten.
The expectation side uses hand-derived fractions/independent constructions.
"""
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/latent-image-foundations-check-v1.json'
checks = []


def close(a, b):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, float(b), rel_tol=1e-12, abs_tol=1e-12)
    return a == b


def check(name, observed, expected, meaning):
    passed = close(observed, expected)
    checks.append(dict(name=name, observed=observed, expected=expected, passed=passed, meaning=meaning))
    if not passed:
        raise AssertionError(name)


def mm(a, b):
    if not a or not b or any(len(r) != len(a[0]) for r in a) or any(len(r) != len(b[0]) for r in b):
        raise ValueError('nonempty rectangular matrices required')
    if len(a[0]) != len(b):
        raise ValueError('projection input widths do not match')
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def gaussian_kl(mu0, v0, mu1, v1):
    if v0 <= 0 or v1 <= 0:
        raise ValueError('positive variance required; boundary needs its own likelihood')
    return 0.5 * (math.log(v1 / v0) + (v0 + (mu0 - mu1) ** 2) / v1 - 1)


def identity(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def run():
    # Spatial area is not scalar count, memory bytes, compressed file size, or runtime.
    pixels, sites, scalars = 512 * 512 * 3, 64 * 64, 64 * 64 * 4
    check('spatial-sites', 512 * 512 / sites, 64, 'f=8 reduces spatial sites by 64')
    check('scalar-count', pixels / scalars, 48, 'RGB to four latent channels changes the ratio')
    check('raw-f32-memory', [pixels * 4, scalars * 4], [3145728, 65536], 'Only contiguous element payload; no activations or allocator overhead')
    check('u8-input-vs-f32-latent', pixels / (scalars * 4), 12, 'Raw payload ratio changes with dtype; neither side is a PNG/JPEG file')

    xs = [[1.0, -1.0], [-1.0, 1.0]]
    enc = [sum(x) / 2 for x in xs]
    recon = [[z, z] for z in enc]
    mse = [sum((a - b) ** 2 for a, b in zip(x, y)) / 2 for x, y in zip(xs, recon)]
    check('encoder-collision', enc, [0, 0], 'Two distinct examples are mapped to one latent')
    check('collision-reconstruction', mse, [1, 1], 'This deterministic decoder cannot recover both originals')
    train = [-1.0, 1.0]
    check('perfect-reconstruction-bad-prior', [sum((x - x) ** 2 for x in train), len(set([1.0])) / len(set(train))], [0, 0.5], 'Identity AE plus a point-mass prior: zero reconstruction error but half the finite modes covered')

    z = [2.0, 6.0]
    mean = sum(z) / len(z)
    sd = math.sqrt(sum((x - mean) ** 2 for x in z) / len(z))
    scaled = [x / sd for x in z]
    sm = sum(scaled) / len(scaled)
    check('divide-std-not-center', [sm, sum((x - sm) ** 2 for x in scaled) / len(scaled)], [2, 1], 'LDM F equation divides by a pooled standard deviation; it does not subtract mean')
    alpha, sigma, signal_var = 0.8, 0.6, 2.0
    snr = alpha ** 2 * signal_var / sigma ** 2
    scaled_snr = alpha ** 2 * (3 ** 2 * signal_var) / sigma ** 2
    check('effective-snr-scale', [snr, scaled_snr, scaled_snr / snr], [32 / 9, 32, 9], 'Multiplying latent by three multiplies signal variance/SNR by nine')

    # General scalar Gaussian formulas, with an independent rational expectation.
    a_s, a_t, v_s, v_t = 0.8, 0.6, 0.36, 0.64
    ratio = a_t / a_s
    transition_var = v_t - ratio ** 2 * v_s
    post_var = transition_var * v_s / v_t
    c_t, c_0 = ratio * v_s / v_t, a_s * transition_var / v_t
    check('posterior-interior', [transition_var, post_var, c_t, c_0], [7 / 16, 63 / 256, 27 / 64, 35 / 64], 'Positive-variance s<t interval; alpha is cumulative amplitude')
    weight = 0.5 * (a_s ** 2 / v_s - a_t ** 2 / v_t)
    check('snr-x0-weight', c_0 ** 2 / (2 * post_var), 175 / 288, 'Mean Gaussian KL gives the x0 squared-error coefficient')
    check('snr-equivalent-expression', weight, 175 / 288, 'Independent SNR difference agrees for an interior interval')
    x_t, x_0, x_hat = 0.25, -0.5, 0.3
    kl = gaussian_kl(c_t * x_t + c_0 * x_0, post_var, c_t * x_t + c_0 * x_hat, post_var)
    check('kl-vs-reconstruction', kl, 7 / 18, 'Direct density KL equals 175/288 times the squared error 0.64')
    zero_var_rejected = False
    try:
        gaussian_kl(0, 0, 0, 0)
    except ValueError:
        zero_var_rejected = True
    check('boundary-is-not-interior', zero_var_rejected, True, 'sigma_0=0 must not be treated as positive-variance Gaussian KL')
    prior0 = gaussian_kl(0, v_t, 0, 1)
    prior2 = gaussian_kl(a_t * 2, v_t, 0, 1)
    check('prior-not-only-snr', prior2 - prior0, 0.72, 'Same alpha/sigma/dimension, different x0 norms change terminal KL')

    h = [[1, 0], [0, 1]]
    cond = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    q = mm(h, [[1, 0], [0, 1]])
    k = mm(cond, [[1, 0], [0, 1], [1, 1]])
    v = mm(cond, [[2, 0], [0, 2], [1, 1]])
    logits = mm(q, list(map(list, zip(*k))))
    weights = []
    for row in logits:
        scores = [x / math.sqrt(2) for x in row]
        exps = [math.exp(x - max(scores)) for x in scores]
        weights.append([x / sum(exps) for x in exps])
    y = mm(weights, v)
    check('cross-attention-shapes', [len(logits), len(logits[0]), len(y), len(y[0])], [2, 3, 2, 2], 'Two image queries attend to three condition positions and return two image-position outputs')
    check('cross-attention-row-normalization', [sum(row) for row in weights], [1, 1], 'Softmax normalizes over condition positions')
    u = math.exp(1 / math.sqrt(2))
    hi, lo = 3 * u / (2 * u + 1), (u + 2) / (2 * u + 1)
    check('cross-attention-values', y, [[hi, lo], [lo, hi]], 'Independent scalar expansion verifies weighted values')
    mismatch_rejected = False
    try:
        mm(h, [[1, 0], [0, 1], [1, 1]])
    except ValueError:
        mismatch_rejected = True
    check('wrong-query-width-rejected', mismatch_rejected, True, 'A 2-wide image feature cannot use a 3-row query projection')

    # epsilon = -sigma*score, so adding a likelihood gradient to score subtracts it from epsilon.
    a, s, zt, eps = F(4, 5), F(3, 5), F(1, 2), F(1, 4)
    target = F(131, 80)
    xbase = (zt - s * eps) / a
    likelihood_grad = (target - xbase) / a  # constant epsilon predictor, decoder/task transform identity
    eps_correct = eps - s * likelihood_grad
    eps_printed = eps + s * likelihood_grad
    xcorrect, xprinted = (zt - s * eps_correct) / a, (zt - s * eps_printed) / a
    check('score-to-epsilon-sign', [float(eps_correct), float(eps_printed)], [-0.65, 1.15], 'Bayes score increment versus printed plus sign in LDM supplemental Eq16')
    check('guidance-conditional-gradient', float(likelihood_grad), 1.5, 'Gradient of negative half squared observation residual, including dx0/dzt=1/alpha')
    check('guidance-x0-movement', [float(xbase), float(xcorrect), float(xprinted)], [0.4375, 1.1125, -0.2375], 'Under the stated simple predictor only, corrected sign moves toward the target')
    losses = [float((target - x) ** 2 / 2) for x in [xbase, xcorrect, xprinted]]
    check('guidance-residual-direction', losses, [0.72, 0.1378125, 1.7578125], 'Finite counterexample, not a guarantee that arbitrary large guidance decreases nonlinear image loss')
    # Central difference verifies the actual observation objective's gradient separately.
    def log_likelihood(zvalue):
        return -0.5 * (float(target) - (zvalue - float(s * eps)) / float(a)) ** 2
    step = 1e-4
    fd = (log_likelihood(float(zt) + step) - log_likelihood(float(zt) - step)) / (2 * step)
    check('guidance-gradient-finite-difference', fd, 1.5, 'Central difference of the scalar quadratic objective')


if __name__ == '__main__':
    if OUT.exists():
        raise SystemExit('Evidence exists; read it, or create a separately named version after a meaningful change.')
    result = dict(created_at=datetime.now(timezone.utc).isoformat(), scope='Original finite deterministic arithmetic; no model inference/training or author-code execution', checks=checks, passed=False)
    try:
        run()
        result['passed'] = True
    except Exception as exc:
        result['error'] = repr(exc)
        raise
    finally:
        result['source'] = identity(Path(__file__))
        result['check_count'] = len(checks)
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(dict(passed=result['passed'], check_count=len(checks), output=identity(OUT))))
