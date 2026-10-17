"""Original deterministic examples after VAE/CFG reading; no ML execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/latent-image-vae-cfg-check-v1.json'
checks = []


def equal(a, b):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if isinstance(a, (float, int)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-8)
    return a == b


def check(name, observed, expected, boundary):
    passed = equal(observed, expected)
    checks.append(dict(name=name, observed=observed, expected=expected, passed=passed, boundary=boundary))
    assert passed, name


def log_normal(x, mean, var):
    if var <= 0:
        raise ValueError('positive variance required')
    return -0.5 * (math.log(2 * math.pi * var) + (x - mean) ** 2 / var)


def kl(m0, v0, m1, v1):
    return 0.5 * (math.log(v1 / v0) + (v0 + (m0 - m1) ** 2) / v1 - 1)


def central(f, x):
    h = 1e-5
    return (f(x + h) - f(x - h)) / (2 * h)


def run():
    # p(z)=N(0,1), p(x|z)=N(z,1), observed x=1; complete the square.
    x, mu, var = 1.0, 0.2, 0.8
    post_var = 1 / (1 + 1)
    post_mu = post_var * x
    check('posterior-from-precisions', [post_mu, post_var], [0.5, 0.5], 'Analytic scalar Gaussian model, not an encoder prediction')
    expected_log_likelihood = -0.5 * math.log(2 * math.pi) - 0.5 * ((x - mu) ** 2 + var)
    kl_prior = kl(mu, var, 0, 1)
    elbo = expected_log_likelihood - kl_prior
    log_evidence = log_normal(x, 0, 2)
    posterior_gap = kl(mu, var, post_mu, post_var)
    check('elbo-identity', log_evidence - elbo, posterior_gap, 'Gap to true posterior KL is distinct from regularizer KL to prior')
    check('two-kl-values', [kl_prior, posterior_gap], [0.03157177565710485, 0.15499818537713222], 'Both positive and different at q=N(.2,.8)')
    optimum_elbo = -0.5 * math.log(2 * math.pi) - 0.5 * ((x - post_mu) ** 2 + post_var) - kl(post_mu, post_var, 0, 1)
    check('tight-bound-at-true-posterior', optimum_elbo, log_evidence, 'Only this exact analytic posterior makes the gap zero')
    single_estimate = log_normal(x, post_mu, 1) - kl(post_mu, post_var, 0, 1)
    check('one-noise-value-is-not-a-pointwise-bound', single_estimate - log_evidence, 0.25, 'At chosen epsilon=0, analytic-KL plus one reconstruction term exceeds log evidence; this was not a random draw')

    def negative_elbo(m, ell):
        v = math.exp(ell)
        return 0.5 * math.log(2 * math.pi) + 0.5 * ((x - m) ** 2 + v) + 0.5 * (m * m + v - 1 - ell)
    ell = math.log(var)
    check('pathwise-parameter-gradients', [central(lambda m: negative_elbo(m, ell), mu), central(lambda l: negative_elbo(mu, l), ell)], [-0.6, 0.3], 'Derivatives of expected negative ELBO with respect to mu and log variance')
    # +/-1 is a deterministic two-point quadrature matching E epsilon and E epsilon^2.
    sample_losses, grad_mu, grad_ell = [], [], []
    for noise in [-1.0, 1.0]:
        z = mu + math.exp(ell / 2) * noise
        sample_losses.append(-log_normal(x, z, 1) + kl_prior)
        grad_mu.append(z - x + mu)
        grad_ell.append((z - x) * 0.5 * math.exp(ell / 2) * noise + 0.5 * (var - 1))
    check('two-point-quadratic-expectation', sum(sample_losses) / 2, negative_elbo(mu, ell), 'Exact for this quadratic only, not Gaussian Monte Carlo samples or a universal integration rule')
    check('two-point-pathwise-gradients', [sum(grad_mu) / 2, sum(grad_ell) / 2], [-0.6, 0.3], 'Noise is held fixed while differentiating the transformed sample')
    check('detached-reconstruction-loses-gradients', [mu, 0.5 * (var - 1)], [0.2, -0.1], 'Remaining KL gradients after wrongly detaching the latent differ from full gradients')
    check('variance-vs-standard-deviation', [math.exp(ell / 2) ** 2, math.exp(ell) ** 2], [0.8, 0.64], 'Using exp(logvar) as sampling standard deviation produces the wrong variance')
    check('reduction-changes-relative-kl', [(4 * 1 + 2) / 4, 1 + 2], [1.5, 3], 'Mean only over reconstruction pixels is not a common scaling of the total negative ELBO')

    # Finite distributions demonstrate the chain rule for KL, not continuous VAE training.
    q_rows = [[0.9, 0.1], [0.1, 0.9]]
    px, pz = [0.5, 0.5], [0.5, 0.5]
    qz = [sum(px[i] * q_rows[i][j] for i in range(2)) for j in range(2)]
    each = [sum(q * math.log(q / p) for q, p in zip(row, pz)) for row in q_rows]
    mutual = sum(px[i] * q_rows[i][j] * math.log(q_rows[i][j] / qz[j]) for i in range(2) for j in range(2))
    aggregate_kl = sum(q * math.log(q / p) for q, p in zip(qz, pz))
    check('aggregate-vs-per-example', [aggregate_kl, sum(p * k for p, k in zip(px, each))], [0, 0.3680642071684971], 'Matching aggregate posterior to prior does not mean each conditional posterior equals prior')
    check('information-plus-aggregate-kl', sum(p * k for p, k in zip(px, each)), mutual + aggregate_kl, 'KL chain rule with explicit finite sums')

    ec, eu = [0.2, -0.4], [0.8, 0.1]
    def mix_s(s):
        return [u + s * (c - u) for c, u in zip(ec, eu)]
    def mix_w(w):
        return [(1 + w) * c - w * u for c, u in zip(ec, eu)]
    check('cfg-endpoints', [mix_s(0), mix_s(1)], [eu, ec], 's0 unconditional; s1 conditional; this is not the original paper w convention')
    check('cfg-scale-conversion', mix_w(3), mix_s(4), 'Original w=3 is s=4, not s=3')
    check('cfg-extrapolation', mix_s(4), [-1.6, -1.9], 's>1 is extrapolation and may amplify branch errors, not a convex average')
    pdrop, lc, lu = 0.2, 2, 5
    check('conditioning-drop-mixture-loss', (1 - pdrop) * lc + pdrop * lu, 2.6, 'Independent condition dropping changes branch weighting while keeping the same data marginal')
    drop_by_class = [0.1, 0.9]
    dropped_mass = [p * d for p, d in zip(px, drop_by_class)]
    check('class-dependent-drop-bias', [m / sum(dropped_mass) for m in dropped_mass], [0.1, 0.9], 'Class-dependent dropping would bias null-branch data away from the original .5/.5 marginal')

    # Exact equal-prior two-Gaussian mixture at z=1.
    z, means = 1.0, [-1.0, 1.0]
    masses = [0.5 * math.exp(log_normal(z, m, 1)) for m in means]
    weights = [p / sum(masses) for p in masses]
    conditional_scores = [-(z - m) for m in means]
    marginal_score = sum(w * s for w, s in zip(weights, conditional_scores))
    def log_mixture(y):
        return math.log(sum(0.5 * math.exp(log_normal(y, m, 1)) for m in means))
    check('marginal-score-posterior-weights', [weights[1], marginal_score], [1 / (1 + math.exp(-2)), -2 / (1 + math.exp(2))], 'Correct weights depend on the observed noisy point')
    check('marginal-score-density-derivative', central(log_mixture, z), marginal_score, 'Derivative of log mixture agrees with posterior-weighted conditional scores')
    check('prior-weighted-score-is-wrong', sum(0.5 * s for s in conditional_scores), -1, 'Prior-weighted average differs from the correct value about -.2384')
    check('nonconservative-field', 0 + 1 + 1 + 0, 2, 'Integral of F=(-y,x) around the unit square is nonzero, so it has no scalar potential')

    # A valid class-conditional joint: pc=N(1,1), pu=N(0,4), P(c)=1/4.
    # max pc/pu = 2 exp(1/6) < 4, so the residual class density is nonnegative.
    check('guided-example-valid-joint', 0.25 * 2 * math.exp(1 / 6) < 1, True, 'A genuine conditional component can sit inside this chosen unconditional Gaussian')
    s = 2
    def powered_gaussian(mc, vc, mu_, vu):
        precision = s / vc + (1 - s) / vu
        assert precision > 0
        return ((s * mc / vc + (1 - s) * mu_ / vu) / precision, 1 / precision)
    m0, v0 = powered_gaussian(1, 1, 0, 4)
    check('clean-guided-density', [m0, v0], [8 / 7, 4 / 7], 'Normalized pc^2/pu at the clean layer')
    a2, noise_v = 0.5, 0.5
    a = math.sqrt(a2)
    noisy_power = powered_gaussian(a, a2 * 1 + noise_v, 0, a2 * 4 + noise_v)
    forward_clean_power = [a * m0, a2 * v0 + noise_v]
    check('noisy-guided-density', list(noisy_power), [5 * math.sqrt(2) / 8, 5 / 8], 'Take powers after noising each original distribution')
    check('forward-clean-guided-density', forward_clean_power, [4 * math.sqrt(2) / 7, 11 / 14], 'Noise the already-powered clean density')
    check('guided-density-time-inconsistency', forward_clean_power[1] - noisy_power[1], 9 / 56, 'Pointwise guided score does not alone establish an exact endpoint power-density sampler')


if __name__ == '__main__':
    if OUT.exists():
        raise SystemExit('Frozen evidence already exists; do not overwrite or rerun unchanged.')
    result = dict(created_at=datetime.now(timezone.utc).isoformat(), scope='Deterministic analytic VAE/CFG examples; no model inference, training, dataset or author-code execution', checks=checks, passed=False)
    try:
        run()
        result['passed'] = True
    except Exception as exc:
        result['error'] = repr(exc)
        raise
    finally:
        b = Path(__file__).read_bytes()
        result['source'] = dict(path=Path(__file__).relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
        result['check_count'] = len(checks)
        OUT.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        print(json.dumps(dict(passed=result['passed'], checks=len(checks), path=OUT.relative_to(ROOT).as_posix())))
