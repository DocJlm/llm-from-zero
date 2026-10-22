"""Original CPU scalar-policy illustration. No model, tokenizer, rollout, or paper reproduction."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import platform
import sys


def finite_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError('must be finite')
    return value


def load_case(path):
    if path.stat().st_size > 100_000:
        raise ValueError('case exceeds 100000 bytes')
    case = json.loads(path.read_bytes())
    if set(case) != {'schema', 'provenance', 'cases'} or case['schema'] != 1:
        raise ValueError('unsupported case schema')
    cases = case['cases']
    if not isinstance(cases, list) or not 1 <= len(cases) <= 20:
        raise ValueError('expected 1..20 cases')
    ids = set()
    for row in cases:
        if set(row) != {'id', 'description', 'trajectories'}:
            raise ValueError('unexpected case fields')
        if not isinstance(row['id'], str) or not row['id'] or row['id'] in ids:
            raise ValueError('case IDs must be nonempty and unique')
        ids.add(row['id'])
        trajectories = row['trajectories']
        if not isinstance(trajectories, list) or not 2 <= len(trajectories) <= 16:
            raise ValueError('expected 2..16 trajectories')
        for trajectory in trajectories:
            if set(trajectory) != {'reward', 'steps'}:
                raise ValueError('unexpected trajectory fields')
            reward = trajectory['reward']
            if type(reward) not in (int, float) or not math.isfinite(reward) or not 0 <= reward <= 1:
                raise ValueError('reward must be finite and in [0,1]')
            steps = trajectory['steps']
            if not isinstance(steps, list) or not 1 <= len(steps) <= 128:
                raise ValueError('expected 1..128 steps')
            generated = 0
            for step in steps:
                if set(step) != {'feature', 'action', 'role'}:
                    raise ValueError('unexpected step fields')
                f = step['feature']
                if type(f) not in (int, float) or not math.isfinite(f) or abs(f) > 16:
                    raise ValueError('feature must be finite and in [-16,16]')
                if type(step['action']) is not int or step['action'] not in (0, 1):
                    raise ValueError('action must be integer 0 or 1')
                if step['role'] not in ('generated', 'environment'):
                    raise ValueError('unsupported role')
                generated += step['role'] == 'generated'
            if generated == 0:
                raise ValueError('each trajectory must contain generated steps')
    return case


def selected_steps(row, include_environment):
    return [[s for s in t['steps'] if include_environment or s['role'] == 'generated']
            for t in row['trajectories']]


def evaluate(torch, row, reduction, theta_value, step_size, include_environment=False):
    # All actions/rewards are authored constants. Advantages do not depend on theta.
    trajectories = row['trajectories']
    rewards = [float(t['reward']) for t in trajectories]
    mean_reward = sum(rewards) / len(rewards)
    advantages = [r - mean_reward for r in rewards]
    groups = selected_steps(row, include_environment)
    denominator = len(groups) if reduction == 'sequence' else sum(map(len, groups))
    theta = torch.tensor(theta_value, dtype=torch.float64, device='cpu', requires_grad=True)

    def objective(parameter):
        terms = []
        for advantage, steps in zip(advantages, groups):
            features = torch.tensor([s['feature'] for s in steps], dtype=torch.float64)
            actions = torch.tensor([s['action'] for s in steps], dtype=torch.float64)
            signed_logits = (2 * actions - 1) * parameter * features
            log_probabilities = -torch.nn.functional.softplus(-signed_logits)
            terms.append(advantage * (log_probabilities.mean() if reduction == 'sequence'
                                      else log_probabilities.sum()))
        return torch.stack(terms).sum() / denominator

    value = objective(theta)
    value.backward()
    gradient = float(theta.grad.item())
    # Exactly one scalar gradient-ascent update, not a language-model training step.
    after = theta.detach() + step_size * theta.grad.detach()
    after_value = objective(after)
    return {'case': row['id'], 'reduction': reduction,
            'include_environment_negative_control': include_environment,
            'rewards': rewards, 'advantages': advantages,
            'selected_lengths': list(map(len, groups)),
            'generated_lengths': [sum(s['role'] == 'generated' for s in t['steps']) for t in trajectories],
            'literal_centered_reward_mean': sum(advantages) / len(advantages),
            'literal_expression_has_theta_dependency': False,
            'theta_before': theta_value, 'objective_before': float(value.item()),
            'autograd_gradient': gradient, 'step_size': step_size,
            'theta_after': float(after.item()), 'objective_after': float(after_value.item())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=Path, default=Path(__file__).with_name('case-v1.json'))
    parser.add_argument('--out', type=Path, required=True, help='a new output directory; existing paths are refused')
    parser.add_argument('--theta', type=finite_number, default=0.0)
    parser.add_argument('--step', type=finite_number, default=0.1)
    args = parser.parse_args()
    if abs(args.theta) > 8 or not 0 < args.step <= 0.25:
        parser.error('require abs(theta)<=8 and 0<step<=0.25')
    if args.out.exists():
        parser.error('output already exists; choose a new directory')
    try:
        case = load_case(args.case)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    try:
        import torch
    except ImportError:
        parser.error('CPU PyTorch is required; no installation or download is performed')
    torch.set_num_threads(1)
    rows = []
    for row in case['cases']:
        for reduction in ('sequence', 'token'):
            rows.append(evaluate(torch, row, reduction, args.theta, args.step))
            if any(s['role'] == 'environment' for t in row['trajectories'] for s in t['steps']):
                rows.append(evaluate(torch, row, reduction, args.theta, args.step, True))
    assert all(math.isfinite(r[k]) for r in rows for k in
               ['objective_before', 'autograd_gradient', 'theta_after', 'objective_after'])
    sources = []
    for label, path in [('run.py', Path(__file__)), ('case-v1.json', args.case)]:
        b = path.read_bytes()
        sources.append({'name':label, 'bytes':len(b), 'sha256':hashlib.sha256(b).hexdigest()})
    report = {'schema':1, 'scope':'authored Bernoulli scalar-policy mechanism, not GLM training or rollout',
              'python':platform.python_version(), 'torch':torch.__version__, 'device':'cpu', 'dtype':'float64',
              'sources':sources, 'provenance':case['provenance'], 'rows':rows,
              'backward_calls':len(rows), 'scalar_gradient_ascent_updates':len(rows),
              'language_model_updates':0, 'sampled_responses':0, 'gpu_runs':0,
              'weights_downloaded':0, 'upstream_code_executed':False}
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    (args.out/'run.py').write_bytes(Path(__file__).read_bytes())
    (args.out/'case-v1.json').write_bytes(args.case.read_bytes())
    print(json.dumps({'output':str(args.out.resolve()),'rows':len(rows),'backward_calls':len(rows),
                      'scalar_updates':len(rows),'language_model_updates':0},ensure_ascii=False))


if __name__ == '__main__':
    main()
