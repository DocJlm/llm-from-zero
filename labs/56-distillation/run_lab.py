"""Six independent one-step branches with a 448-coordinate scalar oracle."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import torch
import distill as d
import oracle as o


def flat_parameters(named):
    return [v for name, _ in o.SHAPES for v in named[name]]


def flat_gradient(record):
    return flat_parameters(record['parameter_gradients']) + [v for row in record['input_gradients'] for v in row]


def maximum_difference(a, b):
    assert len(a) == len(b)
    return max(abs(x - y) for x, y in zip(a, b))


def source_identity():
    return {name: sha256((d.HERE / name).read_bytes()).hexdigest()
            for name in ('fixture.json', 'distill.py', 'oracle.py', 'run_lab.py')}


def run():
    torch.set_num_threads(1)
    rng_before = torch.random.get_rng_state().clone()
    fixture = d.load_fixture()
    initial = d.initial_parameters(fixture)
    x = d.features(fixture)
    teacher = torch.tensor(fixture['teacher_probabilities'], dtype=torch.float64)
    initial_values = d.parameter_values(initial)
    initial_flat = flat_parameters(initial_values)
    xs = fixture['features']
    measure = d.prepare_measure(initial, x, fixture)
    independent_measure = o.prepare_measure(initial_flat, xs, fixture)
    scalar_logits = o.predict(initial_flat, xs)
    torch_logits = d.predict(initial, x)[1].detach().tolist()
    checks = []

    def check(name, condition, detail=None):
        checks.append({'name': name, 'passed': bool(condition), 'detail': detail})
        if not condition:
            raise AssertionError(name)

    check('all_34_parameters_and_30_inputs', sum(p.numel() for p in initial.values()) == 34 and x.numel() == 30)
    check('scalar_full_forward_matches', maximum_difference(
        [v for row in scalar_logits for v in row], [v for row in torch_logits for v in row]) < 1e-14)
    check('independent_sampler_same_trajectories_and_visits',
          tuple(independent_measure['trajectories']) == measure.trajectories
          and tuple(independent_measure['visits']) == measure.visits)
    teacher_joint = [o.joint(fixture['teacher_probabilities'], p) for p in range(2)]
    check('teacher_joint_matches_fixed_table', maximum_difference(
        [v for row in teacher_joint for v in row],
        [v for row in fixture['teacher_joint_by_prompt'] for v in row]) < 1e-14)
    beams = {str(width): [o.beam(fixture['teacher_probabilities'], p, width) for p in range(2)] for width in (1, 2)}
    check('greedy_differs_from_teacher_modes', [beams['1'][p][0][0] for p in range(2)] == [(0, 0), (1, 1)]
          and [beams['2'][p][0][0] for p in range(2)] == [(1, 1), (0, 0)])

    branches, gradient_records = {}, {}
    for branch in d.BRANCHES:
        parameters = d.initial_parameters(fixture)
        branch_x = d.features(fixture)
        check(branch + '_initial_state_and_independent_storage', d.parameter_values(parameters) == initial_values
              and all(parameters[n].data_ptr() != initial[n].data_ptr() for n in parameters))
        optimizer = torch.optim.SGD(parameters.values(), lr=.05, momentum=0, weight_decay=0)
        optimizer.zero_grad(set_to_none=True)
        loss = d.objective(parameters, branch_x, teacher, branch, measure)
        loss.backward()
        grads = {name: p.grad.detach().reshape(-1).tolist() for name, p in parameters.items()}
        input_grads = branch_x.grad.detach().tolist()
        gradient_record = {'loss': loss.item(), 'parameter_gradients': grads, 'input_gradients': input_grads}
        gradient_records[branch] = gradient_record
        optimizer.step()
        after_values = d.parameter_values(parameters)
        after_flat = flat_parameters(after_values)
        expected_step = [a - .05 * g for a, g in zip(initial_flat, flat_parameters(grads))]
        step_error = maximum_difference(after_flat, expected_step)
        check(branch + '_one_SGD_step', step_error < 1e-14 and optimizer.state_dict()['state'] == {}, step_error)
        with torch.no_grad():
            after_loss = d.objective(parameters, branch_x, teacher, branch, measure).item()
        branches[branch] = {
            'before': gradient_record, 'after_parameters': after_values,
            'after_loss_same_declared_formula_and_base_measure': after_loss,
            'after_fresh_student_prefix_expected_KL': o.objective(after_flat, xs, fixture['teacher_probabilities'],
                                                                 'expected_full_forward_KL', independent_measure),
            'common_joint_metrics_after': o.joint_metrics(after_flat, xs, fixture['teacher_probabilities']),
            'parameter_gradient_norm': math.sqrt(math.fsum(g * g for g in flat_parameters(grads))),
            'step_error': step_error,
            'measure_policy': fixture['finite_differences']['state_measure_by_branch'][branch],
        }

    for branch in d.DIAGNOSTICS:
        gradient_records[branch] = d.evaluate_grad(initial, x, teacher, branch, measure)
    check('fixed_prefix_CE_and_KL_same_gradient', maximum_difference(
        flat_gradient(gradient_records['fixed_CE_T1']), flat_gradient(gradient_records['fixed_forward_KL_T1'])) < 1e-14)
    check('same_T2_scaled_gradient_exactly_four_times', maximum_difference(
        flat_gradient(gradient_records['fixed_soft_CE_T2_scaled']),
        [4 * g for g in flat_gradient(gradient_records['fixed_CE_T2_unscaled'])]) < 1e-14)
    stop = gradient_records['expected_stop_forward_KL']
    full = gradient_records['expected_full_forward_KL']
    check('expected_stop_full_same_forward_value', abs(stop['loss'] - full['loss']) < 1e-14)
    check('fixed_measure_CE_and_KL_same_gradient', maximum_difference(
        flat_gradient(gradient_records['expected_stop_CE']), flat_gradient(stop)) < 1e-14)
    distribution_terms = {}
    for kind, left, right in [('KL', 'expected_full_forward_KL', 'expected_stop_forward_KL'),
                              ('teacher_entropy', 'expected_full_CE', 'expected_full_forward_KL')]:
        terms = d.distribution_term_gradients(initial, x, teacher, kind)
        total = [a + b for a, b in zip(flat_gradient(terms[0]), flat_gradient(terms[1]))]
        difference = [a - b for a, b in zip(flat_gradient(gradient_records[left]), flat_gradient(gradient_records[right]))]
        error = maximum_difference(total, difference)
        check(kind + '_full_gradient_difference_matches_distribution_term', error < 2e-14, error)
        distribution_terms[kind] = {'per_prompt': terms, 'maximum_chain_rule_error': error,
                                    'maximum_absolute_gradient_difference': max(abs(v) for v in difference)}

    # Enumerate both second outcomes, even though the second full-distribution
    # target depends on its prefix rather than on the sampled final outcome.
    probs = measure.base_probabilities
    p = fixture['teacher_probabilities']
    divergences = [math.fsum(pi * math.log(pi / qi) for pi, qi in zip(pr, qr)) for pr, qr in zip(p, probs)]
    enumerated, trajectory_terms = 0., []
    for prompt in range(2):
        for first in (0, 1):
            for second in (0, 1):
                base = 3 * prompt
                mass = probs[base][first] * probs[base + 1 + first][second]
                mean_two = (divergences[base] + divergences[base + 1 + first]) / 2
                enumerated += mass * mean_two / 2
                trajectory_terms.append({'prompt': prompt, 'tokens': [first, second], 'mass': mass,
                                         'mean_token_KL': mean_two})
    check('eight_trajectory_expectation_equals_six_state_weighted_formula', abs(enumerated - full['loss']) < 1e-14)
    sampled_sum = math.fsum(divergences[3 * prompt] + divergences[3 * prompt + 1 + first]
                            for prompt, first, second in measure.trajectories) / 12
    check('twelve_sampled_positions_equal_visit_weighting',
          abs(sampled_sum - gradient_records['sampled_stop_forward_KL']['loss']) < 1e-14)
    changed_final = [(p, first, 1 - last) for p, first, last in measure.trajectories]
    changed_sum = math.fsum(divergences[3 * prompt] + divergences[3 * prompt + 1 + first]
                           for prompt, first, second in changed_final) / 12
    check('last_sampled_outcome_does_not_change_full_token_KL', changed_sum == sampled_sum)
    for branch, unused in [('hard_teacher_mode', [1, 5]), ('fixed_forward_KL_T1', [2, 4]),
                            ('fixed_soft_CE_T2_scaled', [2, 4])]:
        check(branch + '_unused_prefix_input_rows_zero',
              all(v == 0 for row in unused for v in gradient_records[branch]['input_gradients'][row]))

    fd_results = {}
    for branch in d.BRANCHES + ('expected_full_CE',):
        pg, gx = o.finite_differences(initial_flat, xs, fixture['teacher_probabilities'], branch,
                                     independent_measure, step=1e-6)
        actual = flat_gradient(gradient_records[branch])
        fd_flat = pg + [v for row in gx for v in row]
        errors = [abs(a - b) for a, b in zip(actual, fd_flat)]
        worst = max(range(64), key=errors.__getitem__)
        per_tensor, offset = {}, 0
        for name, n in o.SHAPES + [('features', 30)]:
            local = errors[offset:offset + n]
            per_tensor[name] = {'coordinates': n, 'maximum_absolute_error': max(local),
                                'worst_flat_index_within_tensor': max(range(n), key=local.__getitem__)}
            offset += n
        check(branch + '_all_64_scalar_differences', max(errors) < 2e-7, max(errors))
        scalar_before = o.objective(initial_flat, xs, fixture['teacher_probabilities'], branch, independent_measure)
        check(branch + '_scalar_loss_value', abs(scalar_before - gradient_records[branch]['loss']) < 1e-14)
        fd_results[branch] = {'coordinates': 64, 'step': 1e-6, 'maximum_absolute_error': max(errors),
                              'worst_combined_coordinate': worst, 'per_tensor': per_tensor,
                              'parameter_derivatives': pg, 'input_derivatives': gx}
    check('all_448_coordinates_covered', sum(r['coordinates'] for r in fd_results.values()) == 448)
    check('teacher_unchanged_no_gradient_and_no_hidden_training_RNG', teacher.grad is None
          and teacher.tolist() == fixture['teacher_probabilities']
          and torch.equal(rng_before, torch.random.get_rng_state()))
    return {
        'schema': 'lab56-distillation-report-v1',
        'status': 'six_one_step_mechanism_branches_verified_not_language_quality',
        'identity': {'fixture_sha256': d.FIXTURE_SHA, 'fixture': fixture,
                     'source_sha256': source_identity(), 'python': platform.python_version(),
                     'torch': str(torch.__version__), 'dtype': 'float64', 'device': 'cpu', 'threads': 1},
        'initial_parameters': initial_values, 'initial_logits': torch_logits,
        'teacher_probabilities': teacher.tolist(), 'initial_measure': d.measure_record(measure),
        'teacher_beams': beams, 'initial_common_joint_metrics': o.joint_metrics(initial_flat, xs, p),
        'branches': branches,
        'diagnostics_without_updates': {key: gradient_records[key] for key in d.DIAGNOSTICS},
        'distribution_gradient_terms': distribution_terms,
        'exact_trajectory_enumeration': trajectory_terms, 'finite_differences': fd_results,
        'counts': {'student_parameters': 34, 'input_coordinates': 30, 'teacher_constant_entries': 12,
                   'gradient_objectives': 7, 'FD_coordinates': 448, 'FD_scalar_forward_evaluations': 896,
                   'independent_updates': 6, 'sampled_sequences': 6, 'sampled_token_positions': 12,
                   'forward_context_rows_per_predictor_call': 6,
                   'fixed_target_positions': 4, 'sampled_unique_teacher_contexts': sum(c > 0 for c in measure.visits)},
        'tensor_storage_only': {'student_weights_bytes': 272, 'student_gradients_bytes': 272,
                                'teacher_probabilities_bytes': 96, 'features_bytes': 240, 'student_logits_bytes': 96,
                                'scope': 'Listed float64 arrays only; not process RAM or measured peak memory'},
        'checks': checks,
        'limits': ['Teacher is an authored positive probability table, not a trained language model',
                   'Exactly two action tokens, no EOS/PAD/variable lengths/tokenizer/causal sequence shift',
                   'Hard-mode and fixed-KL recipes change both target form and prefixes; not a single-factor comparison',
                   'Fresh on-policy expectation differs from the frozen-measure objective used in one update',
                   'No general checkpoint/resume contract; verification replays these independent one-step calculations'],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, help='New directory; existing directories are refused')
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        raise FileExistsError('Output already exists; choose a new directory')
    report = run()
    if args.output is not None:
        args.output.mkdir(parents=True)
        (args.output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(report['checks']), 'FD_coordinates': report['counts']['FD_coordinates'],
                      'maximum_FD_error': max(r['maximum_absolute_error'] for r in report['finite_differences'].values()),
                      'updates': report['counts']['independent_updates'],
                      'output': str(args.output) if args.output else None}))


if __name__ == '__main__':
    main()
