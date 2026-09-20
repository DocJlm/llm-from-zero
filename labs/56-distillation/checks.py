"""Bounded invalid-input/schema checks, without optimizer steps."""
import argparse
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import json
from pathlib import Path
import torch
import distill as d
from verify_saved import compare


def run():
    fixture = d.load_fixture()
    parameters, x = d.initial_parameters(), d.features()
    teacher = torch.tensor(fixture['teacher_probabilities'], dtype=torch.float64)
    measure = d.prepare_measure(parameters, x, fixture)
    results = []

    def rejects(name, fn, types=(ValueError,)):
        try:
            fn()
        except types as error:
            results.append({'name': name, 'passed': True, 'error': str(error)})
        else:
            raise AssertionError('Expected rejection: ' + name)

    bad_fixture = deepcopy(fixture)
    bad_fixture['vocabulary'].reverse()
    rejects('same_size_vocabulary_order_identity', lambda: d.initial_parameters(bad_fixture))
    bad_fixture2 = deepcopy(fixture)
    bad_fixture2['sampler']['uniform_tapes'][0][0][0] = 1.
    rejects('changed_or_out_of_domain_sampling_tape', lambda: d.prepare_measure(parameters, x, bad_fixture2))
    rejects('nonpositive_temperature', lambda: d.teacher_targets(teacher, 0.))
    rejects('nonfinite_temperature', lambda: d.teacher_targets(teacher, float('nan')))
    rejects('boolean_temperature', lambda: d.teacher_targets(teacher, True))
    bad_teacher = teacher.clone()
    bad_teacher[0] = torch.tensor([0., 1.], dtype=torch.float64)
    rejects('zero_teacher_probability', lambda: d.teacher_targets(bad_teacher))
    rejects('teacher_rows_not_normalized', lambda: d.teacher_targets(teacher * 2))
    rejects('teacher_is_not_trainable', lambda: d.teacher_targets(teacher.clone().requires_grad_()))
    rejects('features_wrong_shape', lambda: d.predict(parameters, x[:5]))
    rejects('features_wrong_precision', lambda: d.predict(parameters, x.float()))
    bad_x = x.detach().clone()
    bad_x[0, 0] = float('inf')
    rejects('features_nonfinite', lambda: d.predict(parameters, bad_x))
    rejects('parameters_missing_field', lambda: d.predict({k: v for k, v in parameters.items() if k != 'b_out'}, x))
    bad_parameters = dict(parameters)
    bad_parameters['b_out'] = torch.zeros(3, dtype=torch.float64)
    rejects('parameters_wrong_shape', lambda: d.predict(bad_parameters, x))
    rejects('root_weights_must_match_recorded_base', lambda: d.validate_measure(replace(measure, root_A=(.1, .2))))
    rejects('visit_counts_must_match_trajectories', lambda: d.validate_measure(replace(measure, visits=(2, 2, 2, 2, 2, 2))))
    rejects('measure_immutable', lambda: setattr(measure, 'visits', ()), (FrozenInstanceError,))
    rejects('unknown_objective', lambda: d.objective(parameters, x, teacher, 'unspecified_on_policy', measure))
    sample = {'identity': {'vocabulary': ['A', 'B'], 'beta': 1.}, 'counts': [2, 2], 'passed': True}
    for name, mutate in [
        ('unknown_top_level_field', lambda v: v.update({'extra': 1})),
        ('missing_nested_identity', lambda v: v['identity'].pop('vocabulary')),
        ('same_length_reordered_vocabulary', lambda v: v['identity']['vocabulary'].reverse()),
        ('numeric_type_not_boolean', lambda v: v.update({'passed': 1})),
        ('same_schema_changed_numerical_value', lambda v: v['identity'].update({'beta': .5})),
        ('wrong_array_length', lambda v: v['counts'].append(2)),
    ]:
        changed = deepcopy(sample)
        mutate(changed)
        rejects('report_schema_' + name, lambda c=changed: compare(c, sample))
    return {'status': 'passed', 'check_count': len(results), 'checks': results,
            'scope': 'Invalid inputs and recursive schema comparator; no optimizer steps. Full real-report replay is separate.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    if args.record and args.record.exists():
        raise FileExistsError('Behavior record already exists')
    result = run()
    if args.record:
        args.record.parent.mkdir(parents=True, exist_ok=True)
        args.record.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'checks': result['check_count']}))


if __name__ == '__main__':
    main()
