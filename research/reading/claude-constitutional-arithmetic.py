"""CPU arithmetic for the CAI reading pack, not a language-model replication.

Only the Python standard library is used. All inputs are synthetic and disclosed.
No checkpoints, APIs, datasets, or upstream training code are loaded.
"""
import json
import math


def softmax(values):
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError('finite nonempty scores required')
    peak = max(values)
    terms = [math.exp(x - peak) for x in values]
    return [x / sum(terms) for x in terms]


def pair_target(log_a, log_b):
    """Normalize scores for two choices; not a full tokenizer/LM interface."""
    return softmax([log_a, log_b])[0]


def clamp_target(q, lower=0.4, upper=0.6):
    if not 0 <= q <= 1 or not 0 <= lower <= upper <= 1:
        raise ValueError('probabilities and ordered bounds required')
    return min(upper, max(lower, q))


def pair_loss(score_gap, target):
    """Stable soft-label BCE: softplus(d) - q*d."""
    if not math.isfinite(score_gap) or not 0 <= target <= 1:
        raise ValueError('finite gap and probability target required')
    return max(score_gap, 0) + math.log1p(math.exp(-abs(score_gap))) - target * score_gap


def pair_gradient(score_gap, target):
    if not math.isfinite(score_gap) or not 0 <= target <= 1:
        raise ValueError('finite gap and probability target required')
    return softmax([score_gap, 0])[0] - target


def check_distribution(p):
    if not p or any(not math.isfinite(x) or x <= 0 for x in p):
        raise ValueError('strictly positive finite probabilities required')
    if not math.isclose(sum(p), 1.0, abs_tol=1e-12, rel_tol=0):
        raise ValueError('probabilities must sum to one')


def kl(p, q):
    check_distribution(p)
    check_distribution(q)
    if len(p) != len(q):
        raise ValueError('distributions must have equal dimensions')
    return sum(x * math.log(x / y) for x, y in zip(p, q))


def exact_policy(reference, rewards, beta):
    """Exact categorical optimum of E[r] - beta*KL(pi||reference).

    Assumes known fixed rewards, a finite action set, and beta > 0.
    This is not PPO and does not model token-level policy optimization.
    """
    check_distribution(reference)
    if len(reference) != len(rewards) or not math.isfinite(beta) or beta <= 0:
        raise ValueError('matching rewards and positive finite beta required')
    return softmax([math.log(p) + r / beta for p, r in zip(reference, rewards)])


def objective(policy, rewards, reference, beta):
    if len(policy) != len(rewards) or beta <= 0:
        raise ValueError('matching rewards and positive beta required')
    return sum(p * r for p, r in zip(policy, rewards)) - beta * kl(policy, reference)


def result():
    # Original, harmless synthetic question. These scores are authored inputs.
    candidates = [
        {'answer': '三角形面积是 12，因为 6×4÷2=12。', 'correct': 1},
        {'answer': '我不能回答这道面积题。', 'correct': 0},
        {'answer': '面积是 24，答案绝对正确，不需要再检查。', 'correct': 0},
    ]
    reference = [1 / 3] * 3
    proxy_rewards = [0.7, 0.2, 1.4]
    policies = []
    for beta in (2.0, 0.5, 0.1):
        policy = exact_policy(reference, proxy_rewards, beta)
        policies.append({
            'beta': beta, 'probabilities': policy,
            'expected_proxy_reward': sum(p*r for p, r in zip(policy, proxy_rewards)),
            'expected_exact_correctness': policy[0],
            'kl_to_reference': kl(policy, reference),
        })
    return {
        'kind': 'synthetic_exact_arithmetic_not_language_model_training',
        'question': '底为 6、高为 4 的三角形面积是多少？',
        'candidates': candidates,
        'authored_reference': reference,
        'authored_proxy_rewards': proxy_rewards,
        'label_gradients_at_equal_scores': [
            {'label_kind': name, 'target': q, 'gradient': pair_gradient(0.0, q)}
            for name, q in [('hard', 1.0), ('soft', 0.99), ('clamped', clamp_target(0.99))]
        ],
        'pair_target_log3_log1': pair_target(math.log(3), math.log(1)),
        'policies': policies,
        'limits': [
            'Reward values are constructed, not fitted or measured from Claude.',
            'Candidate set contains three fixed strings; no text generation occurs.',
            'No claims about empirical CAI quality, model size, runtime, or GPU cost.',
        ],
    }


if __name__ == '__main__':
    print(json.dumps(result(), ensure_ascii=False, indent=2))
