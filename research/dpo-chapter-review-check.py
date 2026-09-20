"""Independent small chapter checks; never import or run Lab55 training."""
import ast
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / 'research/reading/dpo-drafts/direct-preference-optimization.md'
EXPECTED = '28bd14857c6360a610ac346965c5e0c0a6abd276233ab296c7aa37b3cf1f5082'
REPORT = ROOT / 'labs/55-dpo/outputs/cpu-formal-identity-v2/report.json'
OUT = ROOT / 'research/reading/dpo-chapter-review-checks.json'


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': sha256(data).hexdigest()}


def softmax(xs):
    es = [math.exp(x - max(xs)) for x in xs]
    return [v / math.fsum(es) for v in es]


def main():
    assert identity(CHAPTER)['sha256'] == EXPECTED, 'Review source changed'
    text = CHAPTER.read_text(encoding='utf-8')
    blocks = re.findall(r'^```python\s*\n(.*?)^```', text, flags=re.S | re.M)
    assert len(blocks) == 3
    outputs, contexts = [], []
    for i, block in enumerate(blocks, 1):
        tree = ast.parse(block)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module]
                assert all(n == 'math' or n == 'torch' or n.startswith('torch.') for n in names)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {'open', 'exec', 'eval', '__import__', 'compile'}
        # All three complete blocks were manually read first: arithmetic,
        # a 2x8x10 zero-logit backward, arithmetic. No file writes/optimizer.
        context = {'__name__': f'dpo_review_block_{i}'}
        stream = io.StringIO()
        with redirect_stdout(stream):
            exec(compile(block, f'<chapter-block-{i}>', 'exec'), context)
        outputs.append({'block': i, 'sha256': sha256(block.encode()).hexdigest(),
                        'stdout': stream.getvalue()})
        contexts.append(context)
    checks = []

    def check(name, condition, detail=None):
        checks.append({'name': name, 'passed': bool(condition), 'detail': detail})
        assert condition, name

    first, second, third = contexts
    check('block1_gibbs_policy_and_objectives', first['policy'] == [.25, .25, .5]
          and abs(first['objective'](first['q']) - .25993019270997947) < 1e-14
          and abs(first['objective'](first['policy']) - .34657359027997264) < 1e-14)
    gap = first['objective'](first['policy']) - first['objective'](first['q'])
    check('answer1_gap_is_beta_KL', abs(gap - math.log(2) / 8) < 1e-14, gap)
    q, r, beta = first['q'], first['reward'], first['beta']
    shifted = softmax([math.log(p) + (reward + 7) / beta for p, reward in zip(q, r)])
    changed_beta = softmax([math.log(p) + reward for p, reward in zip(q, r)])
    check('answer2_constant_shift_and_beta_are_different',
          max(abs(a - b) for a, b in zip(shifted, first['policy'])) < 1e-14
          and max(abs(a - b) for a, b in zip(changed_beta, first['policy'])) > .05,
          {'reward_plus_7_policy': shifted, 'beta_1_fixed_reward_policy': changed_beta})
    check('answer2_BT_reward_shift_cancels', abs((r[2] + 7) - (r[0] + 7) - (r[2] - r[0])) < 1e-14)
    labels, logits = second['labels'], second['logits']
    check('block2_shift_counts_and_loss', (labels[:, 1:] != -100).sum(-1).tolist() == [6, 3]
          and abs(second['loss'].item() - math.log(2)) < 1e-14)
    check('block2_position0_zero_first_answer_and_EOS_nonzero', logits.grad[:, 0].abs().sum().item() == 0
          and logits.grad[0, 1].abs().sum().item() > 0
          and logits.grad[0, 6].abs().sum().item() > 0
          and logits.grad[1, 3].abs().sum().item() > 0)
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    counts = [sum(v != -100 for v in row[1:]) for row in report['fixture']['labels_unshifted']]
    check('answer3_four_pairs_eight_sequences_thirty_targets', len(report['fixture']['pairs']) == 4
          and counts == [6, 3, 3, 6, 3, 3, 3, 3] and sum(counts) == 30, counts)
    check('block3_nonzero_margin_loss_and_coefficient', abs(third['margin'] + .04521341977171067) < 1e-12
          and abs(third['loss'] - .7160094) < 5e-9
          and abs(third['chosen_derivative'] / 4 + .06391268) < 5e-9)
    m = third['margin']
    h = 1e-6
    def loss_from_chosen_delta(delta):
        u = m + .5 * delta
        return math.log1p(math.exp(-u))
    fd = (loss_from_chosen_delta(h) - loss_from_chosen_delta(-h)) / (2 * h)
    check('answer4_independent_scalar_difference', abs(fd - third['chosen_derivative']) < 1e-9,
          {'finite_difference': fd, 'analytic': third['chosen_derivative'], 'error': abs(fd - third['chosen_derivative'])})
    example_losses = [1., 2., 3., 4.]
    full = math.fsum(example_losses) / 4
    micro = .75 * math.fsum(example_losses[:3]) / 3 + .25 * example_losses[3]
    wrong = .5 * math.fsum(example_losses[:3]) / 3 + .5 * example_losses[3]
    check('answer5_pair_weighting_independent_scalar_example', full == micro == 2.5 and wrong == 3.,
          {'full_pair_mean': full, 'weighted_micro': micro, 'equal_prompt_mean': wrong})
    theta = 1.
    theta_new = theta + 1 / (1 + math.exp(2 * theta))
    old_probs = softmax([-theta, -3 * theta, 0])
    new_probs = softmax([-theta_new, -3 * theta_new, 0])
    old_loss, new_loss = math.log1p(math.exp(-2 * theta)), math.log1p(math.exp(-2 * theta_new))
    check('answer6_actual_scalar_update_decreases_chosen_and_loss',
          new_probs[0] < old_probs[0] and new_probs[1] < old_probs[1]
          and new_probs[0] / new_probs[1] > old_probs[0] / old_probs[1] and new_loss < old_loss,
          {'theta_after': theta_new, 'before': old_probs, 'after': new_probs,
           'loss_before': old_loss, 'loss_after': new_loss,
           'ratio_before': old_probs[0] / old_probs[1], 'ratio_after': new_probs[0] / new_probs[1]})
    summed, averaged = math.log(3.6) - math.log(3), math.log(3.6) / 3 - math.log(3) / 2
    check('length_reduction_reverses_sign', summed > 0 > averaged
          and abs(averaged + .12232819584669996) < 1e-14,
          {'sum': summed, 'mean': averaged})
    components = [10 * 8, 8 * 8, 8 * 24 + 24 + 8 * 8 + 8,
                  8 * 16 + 16 + 16 * 8 + 8, 4 * 8, 2 * 8, 8 * 10]
    check('parameter_and_storage_table_arithmetic', sum(components) == 840
          and sum(components) * 8 * 2 == 13440 and sum(components) * 8 * 3 == 20160, components)
    expected_margins = [[-.04521342, -.01006552, -.04508636, .07016491],
                        [.78009188, .03132335, .39147912, .82807708]]
    check('reported_step_margins_and_losses_match_existing_report',
          all(abs(actual - expected) <= 5.01e-9
              for key, expected in zip(['before', 'after'], expected_margins)
              for actual, expected in zip(report[key]['margins'], expected))
          and abs(report['before']['loss'] - .69720661) < 5e-9
          and abs(report['after']['loss'] - .48346173) < 5e-9)
    check('reported_reference_and_gradient_scope', report['parameters']['reference_all_grad_none']
          and report['parameters']['reference_hash_before'] == report['parameters']['reference_hash_after']
          and report['parameters']['input_pad_embedding_grad_norm'] == 0
          and abs(report['parameters']['output_pad_class_grad_norm'] - .07725) < 5e-6
          and abs(report['parameters']['prompt_explain_embedding_grad_norm'] - .45196) < 5e-6)
    check('reported_840_and_640_are_separate_counts',
          report['oracle']['parameter_differences']['coordinates'] == 840
          and report['oracle']['logit_coordinates'] == 640)
    check('chapter_six_complete_answer_containers', text.count('<details>') == text.count('</details>') == 6)
    payload = {
        'schema': 'dpo-chapter-review-checks-v1', 'passed': True, 'check_count': len(checks),
        'chapter': identity(CHAPTER), 'author_report': identity(REPORT),
        'checker': identity(Path(__file__)), 'blocks': outputs, 'checks': checks,
        'scope': 'Three actual inline Python blocks, independent scalar exercises/counterexamples, and numerical correspondence to selected existing Lab55 report fields. No Lab55 execution, model update, 840-parameter difference rerun or disk checkpoint loading.',
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Refuse to overwrite changed review'
    else:
        OUT.write_text(encoded, encoding='utf-8')
    print(json.dumps({'passed': True, 'checks': len(checks), 'python_blocks': len(blocks),
                      'scalar_gradient_error': abs(fd - third['chosen_derivative'])}))


if __name__ == '__main__':
    main()
