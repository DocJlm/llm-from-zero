"""Finite source-alignment and real CPU/Gloo checks; never loads Qwen weights."""

import argparse
import ast
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import platform
import socket
import sys
import traceback
from types import SimpleNamespace
from typing import Optional

import torch
from torch import nn
from torch.nn import functional as F
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.nn.parallel import DistributedDataParallel as DDP


LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]


def require(value, message):
    if not value:
        raise AssertionError(message)


def identity(path):
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def plain(x):
    if torch.is_tensor(x):
        return x.detach().cpu().tolist()
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    return x


def save_json(path, obj):
    path.write_text(json.dumps(plain(obj), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def tree_difference(a, b):
    a, b = plain(a), plain(b)
    if isinstance(a, dict):
        require(isinstance(b, dict) and a.keys() == b.keys(), 'state dictionary keys differ')
        return max([tree_difference(a[k], b[k]) for k in a] or [0.0])
    if isinstance(a, list):
        require(isinstance(b, list) and len(a) == len(b), 'state sequence lengths differ')
        return max([tree_difference(x, y) for x, y in zip(a, b)] or [0.0])
    if type(a) in (int, float) and type(b) in (int, float):
        return abs(a - b)
    require(a == b, 'state nonnumeric value differs')
    return 0.0


def source_alignment(data):
    """Execute only hash-checked, previously read collator and CE function ASTs."""
    paths = {}
    for row in data['sources']:
        path = ROOT / row['path']
        actual = identity(path)
        require(actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256'],
                'source missing or changed: ' + row['path'])
        paths[path.name] = path
    tree = ast.parse(paths['dataset.py'].read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'TTSDataset')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'collate_fn')
    space = {'torch': torch}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(paths['dataset.py']), 'exec'), space)
    cfg = dict(data['alignment']['config'])
    cfg['talker_config'] = SimpleNamespace(**cfg['talker_config'])
    collator = SimpleNamespace(config=SimpleNamespace(**cfg), lag_num=-1)
    samples = [{'text_ids': torch.tensor([s['text_ids']]),
                'audio_codes': torch.tensor(s['audio_codes']),
                'ref_mel': torch.zeros(1, 2, 3)} for s in data['alignment']['samples']]
    batch = space['collate_fn'](collator, samples)
    positions = lambda mask: [torch.where(row)[0].tolist() for row in mask]
    correct_main = positions(batch['codec_0_labels'][:, 1:] != -100)
    correct_depth = positions(batch['codec_mask'][:, 1:])
    wrong_depth = positions(batch['codec_mask'][:, :-1])
    first = [p[0] for p in positions(batch['codec_mask'])]
    expected = data['alignment']['expected']
    require(first == expected['first_frame'], 'source first-frame offsets')
    require(correct_main == expected['main_prediction_positions'], 'main prediction offsets')
    require(correct_depth == expected['residual_prediction_positions'], 'depth prediction offsets')

    tree = ast.parse(paths['loss_utils.py'].read_text(encoding='utf-8'))
    names = {'fixed_cross_entropy', 'ForCausalLMLoss'}
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    require(len(functions) == 2, 'expected loss functions')
    space = {'torch': torch, 'nn': nn, 'Optional': Optional}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(paths['loss_utils.py']), 'exec'), space)
    shifted = batch['codec_0_labels'][:, 1:]
    logits = torch.zeros(*shifted.shape, 32)
    valid = shifted != -100
    for b, t in valid.nonzero().tolist():
        logits[b, t, shifted[b, t]] = 6.0
    direct = F.cross_entropy(logits.reshape(-1, 32), shifted.reshape(-1), ignore_index=-100)
    double = space['ForCausalLMLoss'](logits, shifted, 32)
    effective = F.pad(shifted, (0, 1), value=-100)[:, 1:]
    reconstructed = F.cross_entropy(logits.reshape(-1, 32), effective.reshape(-1), ignore_index=-100)
    require(torch.equal(double, reconstructed) and double > direct + 1, 'actual loss shifts again')
    current_codes = batch['codec_ids'][batch['codec_mask']]
    residual_targets = current_codes[:, 1:]
    wrong_residual = F.pad(residual_targets, (0, 1), value=-100)[:, 1:]
    require(int(valid.sum()) == expected['main_count'], 'main count includes EOS')
    require(residual_targets.numel() == expected['residual_count'], '15 residual targets per frame')
    require(int((wrong_residual != -100).sum()) == expected['wrong_shifted_residual_count'],
            'default residual shift leaves 14 targets per frame')
    rlogits = torch.zeros(*residual_targets.shape, 8)
    rlogits.scatter_(-1, residual_targets.unsqueeze(-1), 6.0)
    rdirect = F.cross_entropy(rlogits.reshape(-1, 8), residual_targets.reshape(-1))
    rdouble = space['ForCausalLMLoss'](rlogits, residual_targets, 8)
    require(rdouble > rdirect + 1, 'residual shift negative control')

    # A causal prefix-sum counterexample, not a Qwen hidden-state simulation.
    original = batch['codec_ids'].double().sum(-1)
    changed = original.clone()
    changed[0, first[0]] += 7.0  # Change a current-frame residual component.
    h1, h2 = original.cumsum(1), changed.cumsum(1)
    require(h1[0, first[0]-1] == h2[0, first[0]-1], 'previous state excludes current frame')
    require(h1[0, first[0]] != h2[0, first[0]], 'same-frame state can leak residual target')

    projection = nn.Sequential(nn.Linear(4, 5), nn.SiLU(), nn.Linear(5, 3)).double()
    with torch.no_grad():
        for p in projection.parameters():
            p.copy_((torch.arange(p.numel(), dtype=torch.float64).reshape(p.shape) + 1) / 20)
    text = torch.arange(8, dtype=torch.float64).reshape(2, 4).requires_grad_()
    mask = torch.tensor([[True], [False]])
    projected = projection(text) * mask
    require(projected.shape == (2, 3) and torch.count_nonzero(projected[1]) == 0, 'projection then mask')
    require(torch.count_nonzero(projection(text * mask)[1]) > 0, 'bias before-mask negative control')
    projected.sum().backward()
    require(torch.count_nonzero(text.grad[0]) > 0 and torch.count_nonzero(text.grad[1]) == 0,
            'masked text gradient zero')
    return {'scope': 'isolated upstream collation/loss plus author tensor counterexamples; no Qwen network',
            'batch': batch, 'first_frame': first, 'correct_main_positions': correct_main,
            'correct_depth_positions': correct_depth, 'source_same_frame_positions': wrong_depth,
            'double_shift_main_positions': positions(effective != -100),
            'direct_main_ce': direct, 'source_default_main_ce': double,
            'direct_residual_ce': rdirect, 'source_default_residual_ce': rdouble,
            'residual_targets': residual_targets, 'wrong_shifted_residual_targets': wrong_residual,
            'main_count': int(valid.sum()), 'residual_count': residual_targets.numel(),
            'wrong_shifted_residual_count': int((wrong_residual != -100).sum()),
            'causal_counterexample_previous_delta': h2[0, first[0]-1] - h1[0, first[0]-1],
            'causal_counterexample_same_frame_delta': h2[0, first[0]] - h1[0, first[0]],
            'projection_output': projected, 'projection_text_gradient': text.grad, 'passed': True}


class TwoHead(nn.Module):
    """Author network with two distinct loss denominators, not a speech model."""

    def __init__(self):
        super().__init__()
        self.trunk = nn.Linear(2, 3)
        self.main = nn.Linear(3, 3)
        self.residual = nn.Linear(3, 4)
        self.double()
        with torch.no_grad():
            for p in self.parameters():
                p.copy_((torch.arange(p.numel(), dtype=torch.float64).reshape(p.shape) % 11 - 5) / 20)

    def forward(self, x, main, residual):
        hidden = torch.tanh(self.trunk(x))
        return (F.cross_entropy(self.main(hidden), main, ignore_index=-100, reduction='sum'),
                F.cross_entropy(self.residual(hidden), residual, ignore_index=-100, reduction='sum'))


def tensors(items, names):
    x, main, residual = [], [], []
    for name in names:
        item = items[name]
        x.extend(item['x'])
        main.extend(item['main'])
        residual.extend(item['residual'])
    return torch.tensor(x, dtype=torch.float64), torch.tensor(main), torch.tensor(residual)


def counts(items, names):
    _, main, residual = tensors(items, names)
    return torch.tensor([int((main != -100).sum()), int((residual != -100).sum())])


def objective(sums, denominator, weight, scale=1.0):
    # Zero-count branches retain autograd connectivity to both heads.
    return scale * (sums[0] / denominator[0] if denominator[0] else sums[0] * 0) + (
        scale * weight * sums[1] / denominator[1] if denominator[1] else sums[1] * 0)


def state(model, optimizer, scheduler):
    return plain({'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
                  'scheduler': scheduler.state_dict()})


def setup(data):
    model = TwoHead()
    opt = torch.optim.AdamW(model.parameters(), **data['adamw'])
    scheduler = torch.optim.lr_scheduler.StepLR(opt, step_size=1, gamma=data['scheduler_gamma'])
    return model, opt, scheduler


def one_window(model, opt, scheduler, data, window, rank=None):
    local_names = ([pair[rank] for pair in window] if rank is not None
                   else [name for pair in window for name in pair])
    denominator = counts(data['items'], local_names)
    if rank is not None:
        dist.all_reduce(denominator, op=dist.ReduceOp.SUM)
    opt.zero_grad(set_to_none=True)
    if not denominator.any():
        return {'counts': denominator.tolist(), 'skipped_empty': True,
                'state': state(model.module if rank is not None else model, opt, scheduler)}
    # These draws test RNG restoration only; the network itself is deterministic.
    rng_draw = torch.rand(4).tolist()
    if rank is None:
        objective(model(*tensors(data['items'], local_names)), denominator,
                  data['residual_weight']).backward()
        actual_model = model
    else:
        for i, name in enumerate(local_names):
            context = model.no_sync() if i < len(local_names) - 1 else nullcontext()
            with context:
                sums = model(*tensors(data['items'], [name]))
                objective(sums, denominator, data['residual_weight'], dist.get_world_size()).backward()
        actual_model = model.module
    gradient = plain({n: p.grad for n, p in actual_model.named_parameters()})
    opt.step()
    scheduler.step()
    return {'counts': denominator.tolist(), 'skipped_empty': False, 'gradient': gradient,
            'rng_draw': rng_draw, 'state': state(actual_model, opt, scheduler)}


def worker(rank, data, out_str, port, input_sha):
    out = Path(out_str)
    torch.set_num_threads(data['threads'])
    try:
        dist.init_process_group('gloo', init_method=f'tcp://127.0.0.1:{port}?use_libuv=0',
                                rank=rank, world_size=data['world_size'], timeout=timedelta(seconds=90))
        model, opt, scheduler = setup(data)
        wrapped = DDP(model)
        torch.manual_seed(9300 + rank)
        first = one_window(wrapped, opt, scheduler, data, data['windows'][0], rank)
        checkpoint = {'model': model.state_dict(), 'optimizer': opt.state_dict(),
                      'scheduler': scheduler.state_dict(), 'torch_rng': torch.get_rng_state(),
                      'next_window': 1, 'optimizer_updates': 1, 'input_sha256': input_sha,
                      'rank': rank, 'world_size': data['world_size']}
        path = out / f'rank-{rank}-checkpoint.pt'
        torch.save(checkpoint, path)
        dist.barrier()
        continuous = [one_window(wrapped, opt, scheduler, data, w, rank) for w in data['windows'][1:]]
        saved = torch.load(path, weights_only=True, map_location='cpu')
        require(saved['input_sha256'] == input_sha and saved['rank'] == rank
                and saved['world_size'] == data['world_size'], 'checkpoint identity')
        require(saved['next_window'] == 1 and saved['optimizer_updates'] == 1, 'checkpoint cursor')
        model.load_state_dict(saved['model'])
        opt.load_state_dict(saved['optimizer'])
        scheduler.load_state_dict(saved['scheduler'])
        torch.set_rng_state(saved['torch_rng'])
        resumed = [one_window(wrapped, opt, scheduler, data, w, rank)
                   for w in data['windows'][saved['next_window']:]]
        save_json(out / f'rank-{rank}.json', {'rank': rank, 'first': first, 'continuous': continuous,
                                            'resumed': resumed, 'checkpoint': identity(path)})
    except Exception:
        save_json(out / f'rank-{rank}-failure.json', {'failure': traceback.format_exc()})
        raise
    finally:
        if dist.is_initialized():
            dist.destroy_process_group()


def distributed_check(data, out, input_sha):
    model, opt, scheduler = setup(data)
    torch.manual_seed(9300)
    reference = [one_window(model, opt, scheduler, data, w) for w in data['windows']]
    save_json(out / 'single-process.json', reference)
    # Different local valid counts expose why averaging local means is wrong.
    negative = {}
    for mode in ('local_means', 'missing_world_scale'):
        wrong, _, _ = setup(data)
        for rank in range(data['world_size']):
            names = [pair[rank] for pair in data['windows'][0]]
            denominator = (counts(data['items'], names) if mode == 'local_means'
                           else counts(data['items'], [n for pair in data['windows'][0] for n in pair]))
            objective(wrong(*tensors(data['items'], names)), denominator,
                      data['residual_weight'], 1 / data['world_size']).backward()
        gradient = plain({n: p.grad for n, p in wrong.named_parameters()})
        negative[mode] = {'gradient': gradient,
                          'max_difference_from_global': tree_difference(gradient, reference[0]['gradient'])}
        require(negative[mode]['max_difference_from_global'] > 1e-6, 'negative control not detected')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    mp.spawn(worker, args=(data, str(out), port, input_sha), nprocs=data['world_size'], join=True)
    ranks = [json.loads((out / f'rank-{rank}.json').read_text(encoding='utf-8'))
             for rank in range(data['world_size'])]
    max_gradient = max_state = max_resume = 0.0
    for rank in ranks:
        actual = [rank['first'], *rank['continuous']]
        require([x['counts'] for x in actual] == data['expected_global_counts'], 'global target counts')
        require(sum(not x['skipped_empty'] for x in actual) == data['expected_optimizer_updates'], 'update count')
        for x, y in zip(actual, reference):
            require(x['skipped_empty'] == y['skipped_empty'], 'empty-window decision')
            if not x['skipped_empty']:
                max_gradient = max(max_gradient, tree_difference(x['gradient'], y['gradient']))
            max_state = max(max_state, tree_difference(x['state'], y['state']))
        max_resume = max(max_resume, tree_difference(rank['continuous'], rank['resumed']))
    require(max_gradient <= data['tolerance'] and max_state <= data['tolerance'], 'DDP differs from global reference')
    require(max_resume <= data['tolerance'], 'checkpoint replay differs')
    require(tree_difference(ranks[0]['continuous'][-1]['state'], ranks[1]['continuous'][-1]['state']) == 0,
            'rank states differ')
    return {'backend': 'gloo', 'world_size': data['world_size'], 'dtype': 'float64',
            'max_gradient_difference': max_gradient, 'max_state_difference': max_state,
            'max_resume_difference': max_resume, 'negative_controls': negative,
            'global_counts': [x['counts'] for x in [ranks[0]['first'], *ranks[0]['continuous']]],
            'optimizer_updates': sum(not x['skipped_empty'] for x in
                                     [ranks[0]['first'], *ranks[0]['continuous']]),
            'gpu_or_qwen_training': False, 'passed': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    allowed = (LAB / 'results').resolve()
    if sys.flags.optimize:
        parser.error('optimized Python is excluded')
    if out == allowed or allowed not in out.parents:
        parser.error('output must be a new directory under this lab/results')
    if out.exists():
        parser.error('output already exists; refusing to overwrite')
    inp = LAB / 'training-inputs-v1.json'
    data = json.loads(inp.read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=False)
    (out / 'authored-inputs.json').write_bytes(inp.read_bytes())
    report = {'started_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'torch': str(torch.__version__), 'source': identity(Path(__file__)),
              'input': identity(inp), 'passed': False}
    try:
        torch.set_num_threads(data['distributed']['threads'])
        alignment = source_alignment(data)
        save_json(out / 'alignment.json', alignment)
        report['alignment_passed'] = alignment['passed']
        report['distributed'] = distributed_check(data['distributed'], out, report['input']['sha256'])
        report['passed'] = True
    except Exception:
        report['failure'] = traceback.format_exc()
    save_json(out / 'report.json', report)
    print(json.dumps({'passed': report['passed'], 'out': str(out),
                      'alignment_passed': report.get('alignment_passed'),
                      'failure': report.get('failure'),
                      'distributed_metrics': {k: v for k, v in report.get('distributed', {}).items()
                                              if k != 'negative_controls'}}, ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
