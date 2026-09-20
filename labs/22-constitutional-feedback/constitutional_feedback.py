"""Soft preference labels and one real update of a two-score reward model.

Original CPU teaching arithmetic, inspired by CAI v1 Sections 4.1 and 4.3.
No model generation, API calls, tokenizer, or upstream code is used.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys


def probability_a(score_a, score_b):
    """Stable two-choice normalization; inputs are scalar scores/log-probs."""
    if not all(math.isfinite(v) for v in (score_a, score_b)):
        raise ValueError('Both scores must be finite.')
    peak = max(score_a, score_b)
    a, b = math.exp(score_a - peak), math.exp(score_b - peak)
    return a / (a + b)


def soften(target, lower=0.4, upper=0.6):
    if not 0 <= target <= 1 or not 0 <= lower <= upper <= 1:
        raise ValueError('Target and ordered bounds must be probabilities.')
    return min(upper, max(lower, target))


def preference_loss(score_a, score_b, target):
    """Stable BCE on d=score_a-score_b: softplus(d)-target*d."""
    probability_a(score_a, score_b)  # Validate scalar inputs.
    if not 0 <= target <= 1:
        raise ValueError('Target must be a probability.')
    gap = score_a - score_b
    if not math.isfinite(gap):
        raise ValueError('Score difference is outside finite arithmetic range.')
    return max(gap, 0) + math.log1p(math.exp(-abs(gap))) - target * gap


def one_update(score_a, score_b, target, learning_rate):
    """An actual SGD step on both independent scalar reward scores."""
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError('Learning rate must be positive and finite.')
    before_loss = preference_loss(score_a, score_b, target)
    probability = probability_a(score_a, score_b)
    gradient_a = probability - target
    gradient_b = -gradient_a
    updated_a = score_a - learning_rate * gradient_a
    updated_b = score_b - learning_rate * gradient_b
    return {
        'target_a': target,
        'learning_rate': learning_rate,
        'before': {'score_a': score_a, 'score_b': score_b,
                   'probability_a': probability, 'loss': before_loss},
        'gradients': {'score_a': gradient_a, 'score_b': gradient_b},
        'after': {'score_a': updated_a, 'score_b': updated_b,
                  'probability_a': probability_a(updated_a, updated_b),
                  'loss': preference_loss(updated_a, updated_b, target)},
    }


def make_report(target=0.99, learning_rate=0.5, score_a=0.0, score_b=0.0):
    clamped = soften(target)
    hard = 1.0 if target > 0.5 else (0.0 if target < 0.5 else 0.5)
    updates = {name: one_update(score_a, score_b, q, learning_rate)
               for name, q in [('hard', hard), ('soft', target), ('clamped', clamped)]}
    forward = updates['clamped']
    swapped = one_update(score_b, score_a, 1-clamped, learning_rate)
    direction_gap = math.log(4)  # The initial preference probability is exactly .8.
    return {
        'experiment': 'synthetic_two_scalar_reward_model_one_sgd_step',
        'source_method': 'CAI v1 Section 4.1 and Section 4.3; the toy BCE implementation is an original teaching reduction.',
        'inputs': {
            'question': '底为 6、高为 4 的三角形面积是多少？',
            'answer_a': '面积是 12，因为 6×4÷2=12。',
            'answer_b': '面积是 24，我把底乘高当成了三角形面积。',
            'answer_origin': 'authored teaching examples; not Claude outputs',
            'feedback_probability_origin': 'synthetic input; not measured from a judge model',
            'raw_feedback_target_a': target,
            'initial_score_a': score_a, 'initial_score_b': score_b,
            'learning_rate': learning_rate,
        },
        'normalization_example': {
            'choice_log_probabilities': [math.log(.3), math.log(.1)],
            'conditional_probability_a': probability_a(math.log(.3), math.log(.1)),
            'meaning': 'A has .3 and B has .1 probability before conditioning on these two choices.',
        },
        'updates': updates,
        'swapped_clamped_update': swapped,
        'swap_checks': {
            'before_probability_sum': forward['before']['probability_a'] + swapped['before']['probability_a'],
            'after_probability_sum': forward['after']['probability_a'] + swapped['after']['probability_a'],
            'loss_difference_after': forward['after']['loss'] - swapped['after']['loss'],
        },
        'direction_counterexample': {
            'initial_probability_a': probability_a(direction_gap, 0),
            'hard': one_update(direction_gap, 0, 1, learning_rate),
            'clamped': one_update(direction_gap, 0, .6, learning_rate),
        },
        'limits': [
            'Only two independent scalar scores are updated; there is no language model or shared neural feature extractor.',
            'The label .99 is a disclosed synthetic input, not proof of answer quality or judge calibration.',
            'Swap consistency checks the arithmetic interface, not a real language-model judge position bias.',
            'This is a reward-model fitting example, not policy RL, PPO, or a reproduction of Claude training.',
        ],
    }


def write_report(directory, report):
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=False)
    report['reproduction'] = {
        'python': sys.version.split()[0],
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'randomness': 'none; deterministic scalar arithmetic',
    }
    (destination / 'report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return destination / 'report.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, help='New output directory; existing paths are preserved.')
    parser.add_argument('--target', type=float, default=.99)
    parser.add_argument('--learning-rate', type=float, default=.5)
    parser.add_argument('--score-a', type=float, default=0)
    parser.add_argument('--score-b', type=float, default=0)
    args = parser.parse_args()
    report = make_report(args.target, args.learning_rate, args.score_a, args.score_b)
    path = write_report(args.out, report)
    print(f'Report written to {path}')
    for label, row in report['updates'].items():
        print(f"{label}: target={row['target_a']:.4f}, p={row['before']['probability_a']:.6f} -> {row['after']['probability_a']:.6f}, loss={row['before']['loss']:.6f} -> {row['after']['loss']:.6f}")


if __name__ == '__main__':
    main()
