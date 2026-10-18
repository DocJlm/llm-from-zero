"""Exact, finite video-mechanism examples. No learned model or media pipeline."""
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import argparse
import hashlib
import json
import platform
import sys
import traceback

HERE = Path(__file__).resolve().parent


def rational_json(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [rational_json(v) for v in value]
    if isinstance(value, dict):
        return {k: rational_json(v) for k, v in value.items()}
    return value


def average(values):
    values = list(values)
    return sum(values, Q(0)) / len(values)


def matmul(a, b):
    return [[sum((a[i][k] * b[k][j] for k in range(len(b))), Q(0))
             for j in range(len(b[0]))] for i in range(len(a))]


def inverse2(a):
    determinant = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    if determinant == 0:
        raise ValueError('Singular 2x2 matrix')
    return [[a[1][1] / determinant, -a[0][1] / determinant],
            [-a[1][0] / determinant, a[0][0] / determinant]]


def calculations(data):
    trajectory = data['trajectory']
    base, offsets = trajectory['base'], trajectory['offsets']
    joint = [tuple(x + s for x in base) for s in offsets]
    independent = [tuple(x + s for x, s in zip(base, choices))
                   for choices in product(offsets, repeat=len(base))]

    def marginal(clips, j):
        return {x: Q(count, len(clips)) for x, count in Counter(c[j] for c in clips).items()}

    def valid_probability(clips):
        return average(int(all(b - a == trajectory['required_step'] for a, b in zip(c, c[1:]))) for c in clips)

    yield 'A01', dict(joint_support=len(joint), independent_support=len(independent),
                     marginals_equal=all(marginal(joint, j) == marginal(independent, j) for j in range(len(base))),
                     joint_valid_probability=valid_probability(joint),
                     independent_valid_probability=valid_probability(independent)), dict(joint=joint, independent=independent)

    noise = data['noise_states']
    states = [[Q(alpha) * x + Q(sigma) * e for x, e in zip(noise['clean'], noise['epsilon'])]
              for alpha, sigma in noise['levels']]
    assert all(Q(a)**2 + Q(s)**2 == 1 for a, s in noise['levels'])
    yield 'A02', dict(noised_states=states, media_seconds=[Q(t) for t in data['media_seconds']]), dict(
        axes=['noise_state', 'media_frame'], shape=[len(states), len(states[0])],
        continuous_schedule_defined=False)

    noise_independent = list(product(offsets, repeat=len(base)))
    noise_shared = [tuple([s] * len(base)) for s in offsets]

    def covariance(samples):
        means = [average(s[j] for s in samples) for j in range(len(base))]
        return [[average((s[i] - means[i]) * (s[j] - means[j]) for s in samples)
                 for j in range(len(base))] for i in range(len(base))]

    norms, differences = [], []
    for samples in (noise_independent, noise_shared):
        norms.append(average(sum(x*x for x in s) for s in samples))
        delta_mean = average(s[1] - s[0] for s in samples)
        differences.append(average((s[1] - s[0] - delta_mean)**2 for s in samples))
    yield 'A03', dict(independent_covariance=covariance(noise_independent),
                     shared_covariance=covariance(noise_shared), expected_squared_norm=norms,
                     adjacent_difference_variance=differences), dict(distribution='finite Rademacher, not Gaussian',
                                                                     sample_counts=[len(noise_independent), len(noise_shared)])

    mask_input = data['temporal_mask']
    f = mask_input['video_slots']
    n = f + mask_input['image_slots']
    mask = [[int((i < f and j < f) or i == j) for j in range(n)] for i in range(n)]
    values = mask_input['values']
    masked = [average(v for v, allowed in zip(values, row) if allowed) for row in mask]
    yield 'A04', dict(allowed_positions=sum(map(sum, mask)), masked_values=masked,
                     unmasked_values=[average(values)]*n), dict(mask=mask, logits_on_allowed_positions=0,
                                                               scope='uniform attention only, no neural network')

    attention = data['attention']
    spatial = attention['spatial_positions']
    full = [(frames*spatial)**2 for frames in attention['frames']]
    factored = [frames*spatial**2 + spatial*frames**2 for frames in attention['frames']]
    multiplier = attention['batch'] * attention['heads'] * attention['bytes_per_score']
    yield 'A05', dict(full_score_slots=full, factorized_score_slots_sum=factored,
                     growth=[Q(full[1], full[0]), Q(factored[1], factored[0])],
                     declared_fp32_score_bytes=[full[0]*multiplier, factored[0]*multiplier]), dict(
        measured_peak_memory=False, measured_speed=False, storage='explicit score arrays, factorized sum is not peak')

    gaussian = data['gaussian']
    rho, alpha, sigma = (Q(gaussian[k]) for k in ('rho', 'alpha', 'sigma'))
    assert alpha**2 + sigma**2 == 1
    covariance_x = [[Q(1), rho], [rho, Q(1)]]
    covariance_z = [[alpha**2 * covariance_x[i][j] + (sigma**2 if i == j else 0)
                     for j in range(2)] for i in range(2)]
    gain = [[alpha * v for v in row] for row in matmul(covariance_x, inverse2(covariance_z))]
    gain_sigma = matmul(gain, covariance_x)
    posterior = [[covariance_x[i][j] - alpha * gain_sigma[i][j] for j in range(2)] for i in range(2)]
    mean = [sum((gain[i][j] * Q(gaussian['z'][j]) for j in range(2)), Q(0)) for i in range(2)]
    residual = Q(gaussian['known_clean_a']) - mean[0]
    exact = mean[1] + posterior[1][0] / posterior[0][0] * residual
    independently_conditioned = (rho * sigma**2 * Q(gaussian['known_clean_a'])
                                 + alpha * (1-rho**2) * Q(gaussian['z'][1])) / (alpha**2*(1-rho**2)+sigma**2)
    assert exact == independently_conditioned
    score_adjusted = mean[1] + sigma**2/alpha * gain[0][1]/posterior[0][0] * residual
    mse_derivative = -2 * residual * gain[0][1]
    approximate = mean[1] - Q(gaussian['reconstruction_weight']) * alpha/2 * mse_derivative
    yield 'A06', dict(unconditional_mean_b=mean[1], K_ab=gain[0][1], posterior_variance_a=posterior[0][0],
                     exact_mean_b=exact, score_identity_mean_b=score_adjusted,
                     approximate_reconstruction_mean_b=approximate, detached_reconstruction_correction=Q(0)), dict(
        gain=gain, posterior_covariance=posterior, independent_scalar_derivation=independently_conditioned,
        mse_derivative=mse_derivative, gradient_method='analytic, no autograd', reverse_sampling_run=False)

    parameter = data['parameterization']
    alpha, sigma = Q(parameter['alpha']), Q(parameter['sigma'])
    xhat, epsilon = Q(parameter['xhat']), Q(parameter['epsilon'])
    z = alpha*xhat + sigma*epsilon
    weight, uncond = Q(parameter['paper_cfg_weight']), Q(parameter['unconditional_epsilon'])
    common = 1 + weight
    yield 'A07', dict(z=z, epsilon_from_definition=(z-alpha*xhat)/sigma,
                     epsilon_from_printed_explanation=(z-xhat)/sigma,
                     cfg_paper=(1+weight)*epsilon-weight*uncond,
                     cfg_common=uncond+common*(epsilon-uncond), common_guidance_scale=common), dict(
        source_observation='VDM v2 page2 explanation after equation6 differs from its earlier parameterization',
        upstream_implementation_tested=False)


def identity(path):
    content = path.read_bytes()
    return dict(path=path.name, bytes=len(content), sha256=hashlib.sha256(content).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New directory; existing output is refused.')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('Output already exists; preserve prior evidence and choose a new directory.')
    inputs = json.loads((HERE/'a-inputs-v1.json').read_bytes())
    expected = json.loads((HERE/'a-expected-v1.json').read_bytes())
    sources = [identity(HERE/name) for name in ('A_SPEC_V1.md', 'a-inputs-v1.json', 'a-expected-v1.json', 'a_mechanisms.py')]
    output.mkdir(parents=True)
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                  command=sys.argv, scope='exact finite/analytic mechanism checks only', sources=sources,
                  learned_model_runs=0, optimizer_updates=0, GPU_used=False, checks=[], failure=None)
    try:
        for key, result, detail in calculations(inputs):
            actual = rational_json(result)
            report['checks'].append(dict(id=key, passed=actual == expected[key], actual=actual,
                                         expected=expected[key], detail=rational_json(detail)))
        assert {r['id'] for r in report['checks']} == set(expected)
        assert sources == [identity(HERE/r['path']) for r in sources]
    except Exception:
        report['failure'] = traceback.format_exc()
    report['passed'] = report['failure'] is None and all(r['passed'] for r in report['checks'])
    report['finished_at'] = datetime.now(timezone.utc).isoformat()
    with (output/'report.json').open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(passed=report['passed'], groups=len(report['checks']),
                         failed=[r['id'] for r in report['checks'] if not r['passed']],
                         error=report['failure'], output=str(output/'report.json')), ensure_ascii=False))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
