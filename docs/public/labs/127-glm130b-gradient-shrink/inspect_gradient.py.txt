"""Original CPU scalar autograd experiments, not GLM-130B training or inference."""
import argparse
import hashlib
import json
import math
import platform
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def load(path):
    def reject(value):
        raise ValueError('non-finite JSON constant: ' + value)
    case = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object, parse_constant=reject)
    keys = {'schema', 'embedding', 'projection', 'target', 'alpha', 'learning_rate', 'weight_decay', 'adam_epsilon', 'clip_norm'}
    if not isinstance(case, dict) or set(case) != keys or case['schema'] != 'authored-gradient-shrink-v1':
        raise ValueError('invalid case schema or keys')
    for name in keys - {'schema'}:
        value = case[name]
        if type(value) not in (int, float) or abs(value) > 1e4 or not math.isfinite(value):
            raise ValueError('expected finite numeric value with absolute value <= 10000: ' + name)
    if not 0 <= case['alpha'] <= 1:
        raise ValueError('alpha must be in [0, 1]')
    for name in ['learning_rate', 'adam_epsilon', 'clip_norm']:
        if case[name] <= 0:
            raise ValueError(name + ' must be positive')
    if case['weight_decay'] < 0 or case['learning_rate'] * case['weight_decay'] >= 1:
        raise ValueError('require nonnegative weight decay and learning_rate * weight_decay < 1')
    return case


def inspect(case):
    import torch
    torch.set_num_threads(1)
    counters = {'backward_calls': 0, 'scalar_optimizer_steps': 0, 'pretrained_models_loaded': 0, 'gpu_runs': 0}
    def scalar(value, dtype=torch.float64):
        return torch.tensor(float(value), dtype=dtype, device='cpu', requires_grad=True)
    def value(tensor):
        number = float(tensor.detach())
        return number if math.isfinite(number) else 'nan' if math.isnan(number) else 'inf' if number > 0 else '-inf'
    def shrink(x, alpha):
        return alpha * x + (1 - alpha) * x.detach()
    def objective(e, w, mode='baseline', alpha=None, target=None):
        a = case['alpha'] if alpha is None else alpha
        h = shrink(e, a) if mode == 'egs' else a * e if mode == 'forward_scale' else e
        y = w * h
        t = case['target'] if target is None else target
        return y, 0.5 * (y - t) ** 2
    def backward(loss):
        loss.backward()
        counters['backward_calls'] += 1
    def gradient_case(mode):
        e, w = scalar(case['embedding']), scalar(case['projection'])
        y, loss = objective(e, w, mode)
        backward(loss)
        return {'mode': mode, 'output': value(y), 'loss': value(loss), 'embedding_gradient': value(e.grad), 'projection_gradient': value(w.grad)}

    gradients = [gradient_case(mode) for mode in ['baseline', 'egs', 'forward_scale']]
    tied = []
    for alpha in [1.0, case['alpha']]:
        e = scalar(case['embedding'])
        y = e * shrink(e, alpha)
        loss = 0.5 * (y - case['target']) ** 2
        backward(loss)
        tied.append({'alpha': alpha, 'output': value(y), 'loss': value(loss), 'shared_parameter_gradient': value(e.grad),
                     'expected_gradient': (case['embedding'] ** 2 - case['target']) * case['embedding'] * (1 + alpha)})

    clipped = []
    for mode in ['baseline', 'egs']:
        e, w = scalar(case['embedding']), scalar(case['projection'])
        _, loss = objective(e, w, mode)
        backward(loss)
        before = [value(e.grad), value(w.grad)]
        norm = torch.nn.utils.clip_grad_norm_([e, w], case['clip_norm'], error_if_nonfinite=True, foreach=False)
        clipped.append({'mode': mode, 'before': before, 'norm_before': value(norm), 'after': [value(e.grad), value(w.grad)],
                        'implementation_note': 'PyTorch clip_grad_norm_ uses max_norm / (total_norm + 1e-6), clamped at 1'})

    def optimizer(e, w, name, embedding_lr_factor=1.0, decay=0.0):
        groups = [{'params': [e], 'lr': case['learning_rate'] * embedding_lr_factor},
                  {'params': [w], 'lr': case['learning_rate']}]
        if name == 'SGD':
            return torch.optim.SGD(groups, lr=case['learning_rate'], momentum=0, weight_decay=decay, foreach=False)
        return torch.optim.AdamW(groups, lr=case['learning_rate'], betas=(0.9, 0.95), eps=case['adam_epsilon'], weight_decay=decay, foreach=False)

    def one_step(name, mode, factor=1.0, decay=0.0, alpha=None):
        e, w = scalar(case['embedding']), scalar(case['projection'])
        opt = optimizer(e, w, name, factor, decay)
        y, loss = objective(e, w, mode, alpha=alpha)
        backward(loss)
        before = [value(e), value(w)]
        grads = [value(e.grad), value(w.grad)]
        opt.step()
        counters['scalar_optimizer_steps'] += 1
        after = [value(e), value(w)]
        return {'optimizer': name, 'mode': mode, 'embedding_lr_factor': factor, 'weight_decay': decay,
                'alpha': case['alpha'] if alpha is None else alpha, 'output_before': value(y), 'loss_before': value(loss),
                'gradient': grads, 'before': before, 'after': after, 'delta': [b - a for b, a in zip(before, after)]}
    steps = []
    for name in ['SGD', 'AdamW']:
        steps.extend([one_step(name, 'baseline'), one_step(name, 'egs'), one_step(name, 'baseline', factor=case['alpha'])])
    steps.append(one_step('AdamW', 'egs', decay=case['weight_decay'], alpha=0.0))

    histories = []
    for mode, factor in [('baseline', 1.0), ('egs', 1.0), ('baseline', case['alpha'])]:
        e, w = scalar(case['embedding']), scalar(case['projection'])
        opt = optimizer(e, w, 'AdamW')
        _, loss = objective(e, w)
        backward(loss)
        opt.step()
        counters['scalar_optimizer_steps'] += 1
        opt.zero_grad(set_to_none=True)
        state = {'parameters': [value(e), value(w)], 'moments': [{k: value(s) for k, s in opt.state[p].items()} for p in [e, w]]}
        state_sha = hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()
        opt.param_groups[0]['lr'] *= factor
        y, loss = objective(e, w, mode)
        backward(loss)
        before = [value(e), value(w)]
        opt.step()
        counters['scalar_optimizer_steps'] += 1
        after = [value(e), value(w)]
        histories.append({'second_step_mode': mode, 'second_step_embedding_lr_factor': factor, 'shared_first_step_state': state,
                          'shared_first_step_state_sha256': state_sha, 'second_output_before': value(y), 'second_loss_before': value(loss),
                          'second_delta': [b - a for b, a in zip(before, after)], 'after': after})

    overflow = []
    # A fixed, separate negative control. The loss is FP32; the incoming
    # gradient to the shrink node can already overflow in FP16 multiplication.
    for dtype in [torch.float16, torch.float32]:
        for alpha in [1.0, case['alpha']]:
            e, w = scalar(10, dtype), scalar(100, dtype)
            h = shrink(e, alpha)
            incoming = []
            h.register_hook(lambda grad: incoming.append(value(grad)))
            y = w * h
            loss = 0.5 * (y.float() - 1) ** 2
            backward(loss)
            overflow.append({'dtype': str(dtype), 'alpha': alpha, 'fixed_inputs': {'embedding': 10, 'projection': 100, 'target': 1},
                             'output': value(y), 'fp32_loss': value(loss), 'gradient_arriving_at_shrink': incoming[0],
                             'embedding_gradient': value(e.grad), 'projection_gradient': value(w.grad),
                             'scope': 'actual CPU scalar backward, not a GPU mixed-precision model run; expected non-finite negative control'})
    return {'scope': 'authored CPU scalar autograd and optimizer steps; no pretrained model, tokenizer, training corpus or GPU',
            'environment': {'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu', 'primary_dtype': 'float64'},
            'case': case, 'gradients': gradients, 'shared_output_path': tied, 'global_clipping': clipped, 'first_steps': steps,
            'after_shared_history': histories, 'overflow_negative_control': overflow, 'operations': counters}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=Path, default=Path(__file__).with_name('case-v1.json'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('output directory already exists')
    if args.case.name.casefold() in {'report.json', Path(__file__).name.casefold()}:
        parser.error('case filename would collide with a saved output artifact')
    try:
        case = load(args.case)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    report = inspect(case)
    report['sources'] = [{'name': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
                         for p in [args.case, Path(__file__)]]
    args.out.mkdir(exist_ok=False, parents=True)
    for p in [args.case, Path(__file__)]:
        (args.out / p.name).write_bytes(p.read_bytes())
    (args.out / 'report.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))
    print(json.dumps({'completed': True, **report['operations']}))


if __name__ == '__main__':
    main()
