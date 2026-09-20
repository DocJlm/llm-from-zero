"""Finite-action KL/normalization arithmetic; no model training or upstream import."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'research/reading/grpo-primary-arithmetic-plan.md'
H = 1e-6
TOL = 2e-8


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    checks = []

    def check(name, condition, values):
        assert condition, (name, values)
        checks.append({'name': name, 'passed': True, 'values': values})

    p0, q, old = 0.75, 0.25, (0.5, 0.5)
    z0 = math.log(3.0)

    def sigmoid(z):
        return 1.0 / (1.0 + math.exp(-z))

    def probs(z):
        p = sigmoid(z)
        return (p, 1.0-p)

    def k3_values(z):
        return tuple(u-math.log(u)-1 for u in
                     (q/probs(z)[0], (1-q)/probs(z)[1]))

    def weighted(weights, z):
        return sum(w*v for w, v in zip(weights, k3_values(z)))

    def full_kl(z):
        return sum(p*math.log(p/r) for p, r in zip(probs(z), (q, 1-q)))

    current = probs(z0)
    values = k3_values(z0)
    check('k3_nonnegative_and_equality_case', min(values) >= 0 and 1-math.log(1)-1 == 0,
          {'values': values, 'equal_distribution_value': 0})
    check('current_weighted_k3_matches_full_KL', abs(weighted(current, z0)-full_kl(z0)) < 1e-14,
          {'current_mean': weighted(current, z0), 'full_KL': full_kl(z0)})
    check('old_weighted_k3_is_a_different_expectation', abs(weighted(old, z0)-full_kl(z0)) > 0.1,
          {'old_mean': weighted(old, z0), 'full_KL': full_kl(z0)})

    def corrected(z):
        return sum(o*(p/o)*v for o, p, v in zip(old, probs(z), k3_values(z)))

    check('explicit_importance_ratio_recovers_fixed_state_value', abs(corrected(z0)-full_kl(z0)) < 1e-14,
          {'corrected': corrected(z0), 'scope': 'one fixed prefix only'})
    full_gradient = p0*(1-p0)*math.log(p0*(1-q)/(q*(1-p0)))
    scores = (1-p0, -p0)
    ratios = (q/p0, (1-q)/(1-p0))
    fixed_current_gradient = sum(w*(1-u)*s for w, u, s in zip(current, ratios, scores))
    fixed_old_gradient = sum(w*(1-u)*s for w, u, s in zip(old, ratios, scores))
    check('fixed_sample_gradient_differs_from_complete_KL_gradient',
          abs(fixed_current_gradient-(p0-q)) < 1e-14 and abs(full_gradient-fixed_current_gradient) > 0.08,
          {'full_KL_gradient': full_gradient, 'current_fixed_weight_gradient': fixed_current_gradient,
           'old_fixed_weight_gradient': fixed_old_gradient})
    distribution_term = sum(w*v*s for w, v, s in zip(current, values, scores))
    check('distribution_derivative_supplies_missing_term',
          abs(fixed_current_gradient+distribution_term-full_gradient) < 1e-14,
          {'fixed_sample_term': fixed_current_gradient, 'distribution_term': distribution_term,
           'sum': fixed_current_gradient+distribution_term})
    differences = []
    for name, fn, analytic in (
        ('full_KL', full_kl, full_gradient),
        ('fixed_current_weights', lambda z: weighted(current, z), fixed_current_gradient),
        ('fixed_old_weights', lambda z: weighted(old, z), fixed_old_gradient),
        ('differentiable_importance_correction', corrected, full_gradient),
    ):
        estimate = (fn(z0+H)-fn(z0-H))/(2*H)
        differences.append({'name': name, 'analytic': analytic, 'finite_difference': estimate,
                            'absolute_error': abs(estimate-analytic)})
    check('four_finite_differences_match_their_own_objectives',
          max(row['absolute_error'] for row in differences) < TOL, differences)

    rewards = [0.0, 0.0, 1.0, 1.0]
    mean = sum(rewards)/len(rewards)
    squared = sum((r-mean)**2 for r in rewards)
    population_std = math.sqrt(squared/len(rewards))
    sample_std = math.sqrt(squared/(len(rewards)-1))
    population_adv = [(r-mean)/population_std for r in rewards]
    sample_adv = [(r-mean)/sample_std for r in rewards]
    check('std_conventions_produce_different_advantages',
          population_adv == [-1.0, -1.0, 1.0, 1.0] and population_adv != sample_adv,
          {'rewards': rewards, 'population_std': population_std, 'sample_std': sample_std,
           'population_advantages': population_adv, 'sample_advantages': sample_adv})
    epsilon = 1e-6
    tied_adv = [(r-1)/(0+epsilon) for r in [1.0]*4]
    check('chosen_epsilon_convention_handles_equal_rewards', tied_adv == [0.0]*4,
          {'advantages': tied_adv, 'epsilon': epsilon, 'scope': 'chosen teaching implementation; not specified by original paper'})
    token_contributions = [[2.0], [0.0, 0.0, 0.0]]
    sequence_mean = sum(sum(row)/len(row) for row in token_contributions)/len(token_contributions)
    token_mean = sum(map(sum, token_contributions))/sum(map(len, token_contributions))
    check('sequence_and_token_averages_weight_lengths_differently', sequence_mean == 1 and token_mean == 0.5,
          {'token_contributions': token_contributions, 'sequence_mean': sequence_mean, 'token_mean': token_mean})
    report = {
        'status': 'passed', 'kind': 'original_finite_space_arithmetic_not_training',
        'python': platform.python_version(), 'plan_sha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'inputs': {'current': current, 'reference': [q, 1-q], 'old': old, 'logit': z0},
        'count': len(checks), 'finite_difference_coordinates': 4, 'h': H, 'tolerance': TOL,
        'checks': checks,
    }
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
    if args.output:
        with args.output.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(encoded)
        print(json.dumps({'status': report['status'], 'checks': len(checks),
                          'max_difference_error': max(row['absolute_error'] for row in differences),
                          'output': str(args.output), 'sha256': hashlib.sha256(args.output.read_bytes()).hexdigest()}))
    else:
        print(encoded, end='')


if __name__ == '__main__':
    main()
