"""Write pre-training Lab56 fixture and static counts only.

No Torch, predictor forward, sampled model outputs, optimization or gradients.
Only initialize the specified numeric arrays and verify combinatorial dimensions.
"""
from hashlib import sha256
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/distillation-lab-design-fixture-v2.json'
CHECKS = ROOT / 'research/reading/distillation-lab-design-static-v2.json'


def write_immutable(path, payload):
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if path.exists():
        assert path.read_text(encoding='utf-8') == encoded, 'Design exists with different content'
    else:
        path.write_text(encoded, encoding='utf-8')


def main():
    rng = random.Random(5601)
    shapes = [('W_in', [5, 4]), ('b_hidden', [4]), ('W_out', [4, 2]), ('b_out', [2])]
    arrays = []
    for name, shape in shapes:
        n = 1
        for dim in shape:
            n *= dim
        arrays.append({'name': name, 'shape': shape,
                       'row_major_values': [rng.uniform(-.2, .2) for _ in range(n)]})
    fixture = {
        'schema': 'lab56-distillation-design-v2',
        'status': 'root-approved-design-before-predictor-instantiation-or-training',
        'initialization': {'seed': 5601, 'generator': 'local Python random.Random',
                           'draw': '34 sequential uniform(-0.2,0.2) float64 Python floats',
                           'ordered_parameters': arrays,
                           'scope': 'Frozen numeric initialization only; seed is not a training achievement'},
        'vocabulary': [{'id': 0, 'symbol': 'A', 'meaning': '例子'},
                       {'id': 1, 'symbol': 'B', 'meaning': '练习'}],
        'prompts': [{'id': 0, 'name': '学新概念'}, {'id': 1, 'name': '回顾旧概念'}],
        'prefixes': [[], [0], [1]],
        'row_order': [[0, []], [0, [0]], [0, [1]], [1, []], [1, [0]], [1, [1]]],
        'features': [[1., 0., 1., 0., 0.], [1., 0., 0., 1., 0.], [1., 0., 0., 0., 1.],
                     [0., 1., 1., 0., 0.], [0., 1., 0., 1., 0.], [0., 1., 0., 0., 1.]],
        'teacher_probabilities': [[.6, .4], [.55, .45], [.05, .95],
                                  [.45, .55], [.95, .05], [.4, .6]],
        'teacher_joint_by_prompt': [[.33, .27, .02, .38], [.4275, .0225, .22, .33]],
        'joint_order': [[0, 0], [0, 1], [1, 0], [1, 1]],
        'authored_reference_sequences': [[0, 0], [1, 1]],
        'teacher_mode_sequences': [[1, 1], [0, 0]],
        'fixed_prefix_rows': [0, 1, 3, 5],
        'hard_mode_rows_and_targets': [[0, 1], [2, 1], [3, 0], [4, 0]],
        'sampler': {'temperature': 1., 'draws_per_prompt': 3,
                    'uniform_tapes': [[[.12, .82], [.61, .23], [.92, .67]],
                                     [[.08, .71], [.53, .37], [.88, .94]]],
                    'selection': 'A iff u < Q(A | prefix); equality selects B',
                    'generation_length': 2,
                    'scope': 'Fixed inverse-CDF inputs; outputs must not be computed before approval'},
        'predictor': {'input': 5, 'hidden': 4, 'output': 2, 'activation': 'tanh',
                      'parameter_count': 34, 'parameter_tensors': 4,
                      'dtype': 'float64', 'device': 'cpu', 'dropout': False,
                      'teacher_is_table_not_network': True,
                      'EOS_PAD_and_sequence_shift': 'Absent: exactly two action tokens, prefix-conditioned next-event predictor'},
        'branches': [
            {'id': 'hard_teacher_mode', 'loss': 'teacher beam2 mode hard NLL', 'denominator': 4},
            {'id': 'fixed_forward_KL_T1', 'loss': 'full vocabulary forward KL at authored reference prefixes', 'denominator': 4},
            {'id': 'fixed_soft_CE_T2_scaled', 'loss': '4 * CE(softmax(log P / 2), softmax(z / 2))', 'denominator': 4},
            {'id': 'expected_stop_forward_KL', 'loss': 'two-step student-prefix expectation, freeze root-state weights', 'denominator': 4},
            {'id': 'expected_full_forward_KL', 'loss': 'same forward scalar, differentiate root-state probabilities', 'denominator': 4},
            {'id': 'sampled_stop_forward_KL', 'loss': 'six frozen sampled trajectories, full-token KL at visited prefixes', 'denominator': 12},
        ],
        'update': {'per_branch_steps': 1, 'branches_start_from_same_arrays': True,
                   'total_SGD_updates': 6, 'learning_rate': .05, 'momentum': 0,
                   'weight_decay': 0, 'gradient_clip': False,
                   'scope': 'Budget only; no result, success ordering or loss-decrease assumption'},
        'diagnostics_without_updates': ['fixed_CE_T1_equals_fixed_KL_gradient',
                                       'fixed_T2_unscaled_vs_scaled_gradient_factor_4',
                                       'expected_full_CE_vs_KL_teacher_entropy_distribution_term'],
        'finite_differences': {'main_branch_objectives': 6, 'additional_full_CE_objective': 1,
                               'parameters_per_objective': 34, 'input_coordinates_per_objective': 30,
                               'total_coordinates': 448, 'central_forward_evaluations': 896,
                               'step': 1e-6, 'absolute_tolerance': 2e-7,
                               'state_measure_by_branch': {
                                   'hard_teacher_mode': 'fixed teacher mode; no student state measure',
                                   'fixed_forward_KL_T1': 'fixed authored prefixes; no student state measure',
                                   'fixed_soft_CE_T2_scaled': 'fixed authored prefixes; no student state measure',
                                   'expected_stop_forward_KL': 'freeze root-state probabilities from theta0 and X0',
                                   'expected_full_forward_KL': 'recompute root-state probabilities at every theta/input evaluation',
                                   'sampled_stop_forward_KL': 'freeze trajectory IDs from theta0 and X0; do not resample',
                                   'diagnostic_expected_full_CE': 'recompute root-state probabilities at every theta/input evaluation',
                               },
                               'relative_error': 'report additionally; no division by zero near-zero coordinates'},
        'invalid_contracts': ['vocabulary order or prompt/prefix mapping mismatch',
                              'teacher rows nonpositive, nonfinite or not normalized',
                              'temperature nonpositive or nonfinite', 'wrong feature/logit shape or nonfinite input',
                              'missing parameter names, wrong dtype/shapes or unexpected fields',
                              'uniform tape outside [0,1) or wrong prompt/trajectory/step count',
                              'partial/wrong-order context table', 'extra EOS/PAD/third token',
                              'changed fixture or code identity passed as same report'],
        'artifact_plan': {'json_report': 'initial/gradients/after; teacher state; all branch-specific measures; source identities',
                          'no_checkpoint_resume': True,
                          'verification': 'recompute each one-step branch from frozen arrays, not only stored summaries'},
        'research_dependency': {'path': 'research/reading/distillation-primary-freeze.json',
                                'sha256': '7a9518c501dbe05386157da43a2f5dc6a7424673402a23e41ada87993c8e02e5'},
    }
    assert sum(len(a['row_major_values']) for a in arrays) == 34
    assert len(fixture['features']) == 6 and all(len(row) == 5 for row in fixture['features'])
    assert all(abs(sum(row) - 1) < 1e-14 and min(row) > 0 for row in fixture['teacher_probabilities'])
    assert all(abs(sum(row) - 1) < 1e-14 for row in fixture['teacher_joint_by_prompt'])
    for prompt in range(2):
        p0, pa, pb = fixture['teacher_probabilities'][3 * prompt:3 * prompt + 3]
        joint = [p0[0] * pa[0], p0[0] * pa[1], p0[1] * pb[0], p0[1] * pb[1]]
        assert max(abs(a - b) for a, b in zip(joint, fixture['teacher_joint_by_prompt'][prompt])) < 1e-14
    assert 7 * (34 + 30) == 448 and 2 * 448 == 896
    dependency = ROOT / fixture['research_dependency']['path']
    assert sha256(dependency.read_bytes()).hexdigest() == fixture['research_dependency']['sha256']
    write_immutable(OUT, fixture)
    result = {'schema': 'distillation-lab-design-static-v1', 'status': 'static-design-only-no-training',
              'fixture_sha256': sha256(OUT.read_bytes()).hexdigest(),
              'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
              'checks': {'parameter_count': 34, 'feature_coordinates': 30, 'teacher_rows': 6,
                         'teacher_joint_sequences_per_prompt': 4, 'branches_with_one_update_planned': 6,
                         'FD_coordinates_planned': 448, 'FD_forward_evaluations_planned': 896},
              'not_executed': ['predictor forward', 'model-based sampling', 'loss computation', 'autograd',
                               'finite differences', 'SGD', 'real language model or external APIs']}
    write_immutable(CHECKS, result)
    print(json.dumps({'status': result['status'], 'fixture_sha256': result['fixture_sha256'],
                      'parameters': 34, 'planned_updates_not_executed': 6}))


if __name__ == '__main__':
    main()
