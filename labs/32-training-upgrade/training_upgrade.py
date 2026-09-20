"""A controlled history-length experiment and a single-device training path.

Defaults: CPU/fp32, no writes and no network. CUDA paths require an appropriate
PyTorch installation and device. Only complete optimizer-step boundaries resume.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, nullcontext
import copy
import csv
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import time

# Set before CUDA initialization, and only for this process.
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data/notes-development.jsonl'
SPECIALS = ['<pad>', '<unk>', '<bos>', '<eos>']
PAD, UNK, BOS, EOS = range(4)
IGNORE = -100
SCHEMA = 'lab32-update-boundary-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def object_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def cpu_tree(value):
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().clone()
    if isinstance(value, dict):
        return {key: cpu_tree(item) for key, item in value.items()}
    if isinstance(value, list):
        return [cpu_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(cpu_tree(item) for item in value)
    return copy.deepcopy(value)


def equal(left, right):
    if isinstance(left, torch.Tensor):
        return isinstance(right, torch.Tensor) and left.dtype == right.dtype and left.shape == right.shape and torch.equal(left, right)
    if isinstance(left, dict):
        return isinstance(right, dict) and left.keys() == right.keys() and all(equal(left[k], right[k]) for k in left)
    if isinstance(left, (list, tuple)):
        return type(left) is type(right) and len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    return type(left) is type(right) and left == right


def tensor_hash(state):
    digest = hashlib.sha256()
    for name, value in sorted(state.items()):
        value = value.detach().contiguous().cpu()
        digest.update(name.encode('utf-8'))
        digest.update(str((tuple(value.shape), value.dtype)).encode('ascii'))
        digest.update(bytes(value.view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()


@dataclass(frozen=True)
class Config:
    steps: int = 200
    history_limit: int = 32
    position_capacity: int = 32
    width: int = 32
    heads: int = 4
    hidden: int = 128
    layers: int = 2
    update_targets: int = 16
    microbatch: int = 4
    eval_every: int = 40
    seed: int = 20260920
    shuffle_seed: int = 7101
    learning_rate: float = 0.003
    beta1: float = 0.9
    beta2: float = 0.95
    eps: float = 1e-8
    weight_decay: float = 0.01
    clip_norm: float = 1.0

    def __post_init__(self):
        integers = ('steps', 'history_limit', 'position_capacity', 'width', 'heads', 'hidden', 'layers',
                    'update_targets', 'microbatch', 'eval_every')
        if any(type(getattr(self, k)) is not int or getattr(self, k) < 1 for k in integers):
            raise ValueError('size/count fields must be positive integers')
        if self.history_limit > self.position_capacity or self.width % self.heads:
            raise ValueError('history_limit must fit position_capacity, and width must divide into heads')
        if any(type(s) is not int or not 0 <= s < 2**63 for s in (self.seed, self.shuffle_seed)):
            raise ValueError('seeds must be integers in [0, 2**63)')
        if any(not math.isfinite(x) or x <= 0 for x in (self.learning_rate, self.eps, self.clip_norm)):
            raise ValueError('learning_rate, eps and clip_norm must be finite and positive')
        if not math.isfinite(self.weight_decay) or self.weight_decay < 0:
            raise ValueError('weight_decay must be finite and nonnegative')
        if any(not math.isfinite(x) or not 0 <= x < 1 for x in (self.beta1, self.beta2)):
            raise ValueError('betas must be in [0, 1)')


def read_config(path):
    return Config(**json.loads(Path(path).read_text(encoding='utf-8')))


def read_data():
    documents = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines()]
    ids = [row['id'] for row in documents]
    if len(set(ids)) != len(ids) or any(not row['text'] or row['split'] not in ('train', 'development') for row in documents):
        raise ValueError('invalid or duplicate development document')
    if any(not any(row['split'] == split for row in documents) for split in ('train', 'development')):
        raise ValueError('both train and development documents are required')
    vocabulary = SPECIALS + sorted({c for row in documents if row['split'] == 'train' for c in row['text']})
    return documents, vocabulary


def anchors(documents, vocabulary, config):
    lookup = {token: i for i, token in enumerate(vocabulary)}
    result = {'train': [], 'development': []}
    for row in documents:
        sequence = [BOS] + [lookup.get(c, UNK) for c in row['text']] + [EOS]
        for target_position in range(1, len(sequence)):
            full_start = max(0, target_position - config.position_capacity)
            start = max(full_start, target_position - config.history_limit)
            inputs = sequence[start:target_position]
            result[row['split']].append({'document': row['id'], 'target_position': target_position,
                                        'inputs': inputs, 'positions': list(range(start - full_start, target_position - full_start)),
                                        'target': sequence[target_position]})
    return result


def collate(rows, device='cpu'):
    if not rows or any(not row['inputs'] or len(row['inputs']) != len(row['positions']) for row in rows):
        raise ValueError('collate needs nonempty aligned anchors')
    length = max(len(row['inputs']) for row in rows)
    ids = torch.full((len(rows), length), PAD, dtype=torch.long)
    positions = torch.zeros_like(ids)
    labels = torch.full_like(ids, IGNORE)
    for i, row in enumerate(rows):
        count = len(row['inputs'])
        ids[i, :count] = torch.tensor(row['inputs'], dtype=torch.long)
        positions[i, :count] = torch.tensor(row['positions'], dtype=torch.long)
        labels[i, count - 1] = row['target']
    return tuple(t.to(device) for t in (ids, positions, labels))


class Block(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.heads = config.heads
        self.norm1 = nn.LayerNorm(config.width)
        self.qkv = nn.Linear(config.width, 3 * config.width)
        self.out = nn.Linear(config.width, config.width)
        self.norm2 = nn.LayerNorm(config.width)
        self.up = nn.Linear(config.width, config.hidden)
        self.down = nn.Linear(config.hidden, config.width)

    def forward(self, x):
        batch, length, width = x.shape
        pieces = self.qkv(self.norm1(x)).chunk(3, dim=-1)
        q, k, v = [part.reshape(batch, length, self.heads, width // self.heads).transpose(1, 2) for part in pieces]
        # Explicit float32 scores/softmax retain stability in the bf16 path;
        # q/k projections and value mixing may still be lower precision.
        with torch.autocast(device_type=x.device.type, enabled=False):
            scores = (q.float() @ k.float().transpose(-2, -1)) / math.sqrt(width // self.heads)
            allowed = torch.ones(length, length, dtype=torch.bool, device=x.device).tril()
            scores = scores.masked_fill(~allowed, -torch.inf)
            weights = scores.softmax(dim=-1).to(v.dtype)
        joined = (weights @ v).transpose(1, 2).contiguous().reshape(batch, length, width)
        x = x + self.out(joined)
        return x + self.down(F.gelu(self.up(self.norm2(x)), approximate='none'))


class PortableDecoder(nn.Module):
    def __init__(self, vocabulary_size, config):
        super().__init__()
        self.config = config
        self.vocabulary_size = vocabulary_size
        self.tokens = nn.Embedding(vocabulary_size, config.width)
        self.positions = nn.Embedding(config.position_capacity, config.width)
        self.blocks = nn.ModuleList(Block(config) for _ in range(config.layers))
        self.norm = nn.LayerNorm(config.width)
        self.head = nn.Linear(config.width, vocabulary_size, bias=False)
        for module in self.modules():
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, std=0.1)
                if isinstance(module, nn.Linear) and module.bias is not None:
                    nn.init.zeros_(module.bias)
        self.float()

    def forward(self, ids, positions):
        device = self.tokens.weight.device
        if (ids.ndim != 2 or not ids.numel() or ids.shape != positions.shape
                or ids.dtype != torch.long or positions.dtype != torch.long
                or ids.device != device or positions.device != device):
            raise ValueError('ids/positions must be nonempty matching [B,T] long tensors on the model device')
        if ids.shape[1] > self.config.position_capacity:
            raise ValueError('input time exceeds position capacity')
        if torch.any(ids < 0) or torch.any(ids >= self.vocabulary_size):
            raise ValueError('token ID outside vocabulary')
        if torch.any(positions < 0) or torch.any(positions >= self.config.position_capacity):
            raise ValueError('position ID outside table')
        x = self.tokens(ids) + self.positions(positions)
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x))


def loss_sum(logits, labels):
    if (logits.ndim != 3 or labels.shape != logits.shape[:-1] or labels.dtype != torch.long
            or labels.device != logits.device):
        raise ValueError('logits [B,T,V] and long labels [B,T] must share device')
    valid = labels != IGNORE
    count = int(valid.sum())
    if not count:
        raise ValueError('no effective targets')
    if torch.any(labels[valid] < 0) or torch.any(labels[valid] >= logits.shape[-1]):
        raise ValueError('label outside vocabulary')
    # This cast is differentiable; leaf parameter dtype remains float32.
    total = F.cross_entropy(logits.float().flatten(0, 1), labels.flatten(), ignore_index=IGNORE, reduction='sum')
    return total, count


def select_device(name, precision):
    if precision not in ('fp32', 'bf16'):
        raise ValueError('precision must be fp32 or bf16; fp16/scaler are outside this lab')
    device = torch.device(name)
    if device.type not in ('cpu', 'cuda') or (device.type == 'cpu' and device.index is not None):
        raise ValueError('supported devices are cpu or a single cuda:N')
    if device.type == 'cpu':
        if precision != 'fp32':
            raise ValueError('this lab only enables bf16 autocast on CUDA; use CPU fp32 for checks')
        return device
    if not torch.cuda.is_available():
        raise ValueError('CUDA is unavailable: install a matching CUDA PyTorch build and check the GPU/driver; CPU package cannot run CUDA')
    index = 0 if device.index is None else device.index
    if not 0 <= index < torch.cuda.device_count():
        raise ValueError('CUDA device index is outside the visible device list')
    device = torch.device('cuda', index)
    torch.cuda.set_device(device)
    if precision == 'bf16' and not torch.cuda.is_bf16_supported(including_emulation=False):
        raise ValueError('selected CUDA device does not report native bf16 support; use fp32')
    return device


def autocast_context(device, precision):
    return torch.autocast(device_type='cuda', dtype=torch.bfloat16) if precision == 'bf16' else nullcontext()


def synchronize(device):
    if device.type == 'cuda':
        torch.cuda.synchronize(device)


@contextmanager
def evaluating(model):
    flags = [(module, module.training) for module in model.modules()]
    model.eval()
    try:
        with torch.no_grad():
            yield
    finally:
        for module, flag in flags:
            module.training = flag


def evaluate(model, rows, device, precision, batch_size=32):
    totals, count, unknown = [], 0, 0
    with evaluating(model):
        for start in range(0, len(rows), batch_size):
            ids, positions, labels = collate(rows[start:start + batch_size], device)
            with autocast_context(device, precision):
                total, valid = loss_sum(model(ids, positions), labels)
            totals.append(float(total))
            count += valid
            unknown += int((labels == UNK).sum())
    if not count:
        raise ValueError('evaluation data is empty')
    total = math.fsum(totals)
    return {'nll_sum': total, 'targets': count, 'mean_nll': total / count, 'ppl': math.exp(total / count),
            'unk_targets': unknown, 'unk_fraction': unknown / count}


class Stream:
    def __init__(self, size, batch_size, seed):
        self.size, self.batch_size = size, batch_size
        self.rng = torch.Generator().manual_seed(seed)
        self.order = torch.randperm(size, generator=self.rng).tolist()
        self.cursor, self.epoch = 0, 0

    def next(self):
        if self.cursor == self.size:
            self.order = torch.randperm(self.size, generator=self.rng).tolist()
            self.cursor = 0
            self.epoch += 1
        result = self.order[self.cursor:self.cursor + self.batch_size]
        self.cursor += len(result)
        return result

    def state(self):
        return {'size': self.size, 'batch_size': self.batch_size, 'order': self.order.copy(),
                'cursor': self.cursor, 'epoch': self.epoch, 'rng': self.rng.get_state().clone()}

    def restore(self, state):
        if state['size'] != self.size or state['batch_size'] != self.batch_size:
            raise ValueError('sampler size/config mismatch')
        if (not isinstance(state['order'], list) or any(type(i) is not int for i in state['order'])
                or sorted(state['order']) != list(range(self.size))):
            raise ValueError('sampler order is not a permutation')
        if type(state['cursor']) is not int or not 0 <= state['cursor'] <= self.size:
            raise ValueError('sampler cursor out of range')
        if type(state['epoch']) is not int or state['epoch'] < 0:
            raise ValueError('sampler epoch out of range')
        self.order, self.cursor, self.epoch = state['order'].copy(), state['cursor'], state['epoch']
        self.rng.set_state(state['rng'])


class Trainer:
    def __init__(self, config=Config(), device='cpu', precision='fp32'):
        self.config = config
        self.device = select_device(device, precision)
        self.precision = precision
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cudnn.benchmark = False
        random.seed(config.seed)
        torch.manual_seed(config.seed)
        self.documents, self.vocabulary = read_data()
        self.rows = anchors(self.documents, self.vocabulary, config)
        self.model = PortableDecoder(len(self.vocabulary), config)
        self.initial_parameter_hash = tensor_hash(self.model.state_dict())
        self.model.to(self.device)
        self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=config.learning_rate,
                                          betas=(config.beta1, config.beta2), eps=config.eps,
                                          weight_decay=config.weight_decay, foreach=False)
        self.stream = Stream(len(self.rows['train']), config.update_targets, config.shuffle_seed)
        self.step, self.history, self.evaluations, self.best = 0, [], [], None
        self.update_seconds = 0.0  # Wall-clock diagnostics do not belong in deterministic checkpoints.
        self.measured_targets = 0
        self.identity = {'script_sha256': sha(__file__), 'data_sha256': sha(DATA),
                         'vocabulary_sha256': object_hash(self.vocabulary), 'config_sha256': object_hash(asdict(config))}
        self.runtime = {'device': str(self.device), 'precision': precision, 'python': platform.python_version(),
                        'torch': str(torch.__version__), 'cuda_runtime': torch.version.cuda,
                        'cuda_name': torch.cuda.get_device_name(self.device) if self.device.type == 'cuda' else None}

    def start(self):
        if self.step or self.evaluations:
            raise ValueError('start is only for a fresh run')
        self.record_evaluation()

    def warmup(self):
        # No optimizer, sampler or RNG mutation: no Dropout in this model.
        ids, positions, _ = collate(self.rows['train'][:self.config.microbatch], self.device)
        with evaluating(self.model):
            for _ in range(2):
                with autocast_context(self.device, self.precision):
                    self.model(ids, positions)
        synchronize(self.device)
        if self.device.type == 'cuda':
            torch.cuda.reset_peak_memory_stats(self.device)

    def record_evaluation(self):
        row = {'step': self.step, **{split: evaluate(self.model, rows, self.device, self.precision)
                                    for split, rows in self.rows.items()}}
        self.evaluations.append(row)
        value = row['development']['mean_nll']
        if self.best is None or value < self.best['development_mean_nll']:
            self.best = {'step': self.step, 'development_mean_nll': value, 'model': cpu_tree(self.model.state_dict())}

    def update(self):
        if self.step >= self.config.steps:
            raise ValueError('fixed update budget exhausted')
        synchronize(self.device)
        started = time.perf_counter()
        indices = self.stream.next()
        rows = [self.rows['train'][i] for i in indices]
        # Exactly one valid label per anchor; last update in an epoch can be smaller.
        denominator = len(rows)
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        sums, micro_counts, max_lengths = [], [], []
        for offset in range(0, len(rows), self.config.microbatch):
            ids, positions, labels = collate(rows[offset:offset + self.config.microbatch], self.device)
            with autocast_context(self.device, self.precision):
                total, count = loss_sum(self.model(ids, positions), labels)
                scaled = total / denominator
            if not torch.isfinite(scaled):
                raise ValueError('non-finite loss')
            scaled.backward()  # Outside autocast; do not step/clear per microbatch.
            sums.append(float(total.detach()))
            micro_counts.append(count)
            max_lengths.append(ids.shape[1])
        if sum(micro_counts) != denominator:
            raise ValueError('effective-target denominator disagrees with actual labels')
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.config.clip_norm, error_if_nonfinite=True)
        self.optimizer.step()
        self.optimizer.zero_grad(set_to_none=True)
        synchronize(self.device)
        self.update_seconds += time.perf_counter() - started
        self.measured_targets += denominator
        self.step += 1
        self.history.append({'step': self.step, 'epoch': self.stream.epoch, 'indices': indices,
                             'valid_targets': denominator, 'micro_counts': micro_counts, 'micro_max_lengths': max_lengths,
                             'nll_sum_before_update': math.fsum(sums), 'mean_nll_before_update': math.fsum(sums)/denominator,
                             'gradient_norm_before_clip': float(norm), 'learning_rate': self.optimizer.param_groups[0]['lr']})
        if self.step % self.config.eval_every == 0 or self.step == self.config.steps:
            self.record_evaluation()

    def train_until(self, step):
        if type(step) is not int or not self.step <= step <= self.config.steps:
            raise ValueError('until-step must be between saved step and fixed total budget')
        while self.step < step:
            self.update()

    def checkpoint(self):
        if not self.evaluations or any(p.grad is not None for p in self.model.parameters()):
            raise ValueError('save only after start and at a complete update boundary with cleared gradients')
        state = {'schema': SCHEMA, 'config': asdict(self.config), 'runtime': self.runtime, 'identity': self.identity,
                 'vocabulary': self.vocabulary, 'initial_parameter_hash': self.initial_parameter_hash,
                 'model': self.model.state_dict(), 'optimizer': self.optimizer.state_dict(), 'step': self.step,
                 'sampler': self.stream.state(), 'history': self.history, 'evaluations': self.evaluations,
                 'best': self.best, 'training': self.model.training, 'python_rng': random.getstate(),
                 'cpu_rng': torch.get_rng_state(),
                 'cuda_rng': torch.cuda.get_rng_state(self.device) if self.device.type == 'cuda' else None}
        return cpu_tree(state)

    @classmethod
    def restore(cls, state, device=None, precision=None):
        state = cpu_tree(state)
        required = {'schema', 'config', 'runtime', 'identity', 'vocabulary', 'initial_parameter_hash', 'model', 'optimizer',
                    'step', 'sampler', 'history', 'evaluations', 'best', 'training', 'python_rng', 'cpu_rng', 'cuda_rng'}
        if not isinstance(state, dict) or not required <= state.keys() or state['schema'] != SCHEMA:
            raise ValueError('not a complete Lab32 update-boundary checkpoint')
        saved_runtime = state['runtime']
        device = saved_runtime['device'] if device is None else device
        precision = saved_runtime['precision'] if precision is None else precision
        trainer = cls(Config(**state['config']), device, precision)
        if trainer.runtime != saved_runtime:
            raise ValueError('exact resume requires the same recorded runtime/device/precision; migration is a separate run')
        if trainer.identity != state['identity'] or trainer.vocabulary != state['vocabulary']:
            raise ValueError('source/data/config/vocabulary identity differs')
        if trainer.initial_parameter_hash != state['initial_parameter_hash']:
            raise ValueError('initial parameter identity differs')
        if type(state['step']) is not int or not 0 <= state['step'] <= trainer.config.steps:
            raise ValueError('checkpoint step out of range')
        if [row['step'] for row in state['history']] != list(range(1, state['step'] + 1)):
            raise ValueError('history and step disagree')
        schedule = [0] + [i for i in range(1, state['step']+1) if i % trainer.config.eval_every == 0 or i == trainer.config.steps]
        if [row['step'] for row in state['evaluations']] != schedule:
            raise ValueError('evaluation schedule disagrees')
        best = min(state['evaluations'], key=lambda row: row['development']['mean_nll'])
        if state['best']['step'] != best['step'] or state['best']['development_mean_nll'] != best['development']['mean_nll']:
            raise ValueError('best development selection disagrees')
        trainer.model.load_state_dict(state['model'])
        trainer.optimizer.load_state_dict(state['optimizer'])
        trainer.stream.restore(state['sampler'])
        trainer.step, trainer.history = state['step'], state['history']
        trainer.evaluations, trainer.best = state['evaluations'], state['best']
        trainer.model.train(state['training'])
        torch.set_rng_state(state['cpu_rng'])
        random.setstate(state['python_rng'])
        if trainer.device.type == 'cuda':
            torch.cuda.set_rng_state(state['cuda_rng'], trainer.device)
        return trainer

    def report(self):
        parameters = sum(p.numel() for p in self.model.parameters())
        return {'schema': SCHEMA, 'config': asdict(self.config), 'runtime': self.runtime, 'identity': self.identity,
                'initial_parameter_hash': self.initial_parameter_hash, 'parameters': parameters,
                'raw_fp32_weight_gradient_two_moments_bytes': parameters * 4 * 4,
                'vocabulary': self.vocabulary, 'step': self.step, 'history': self.history, 'evaluations': self.evaluations,
                'best': {key: value for key, value in self.best.items() if key != 'model'},
                'data': {split: {'targets': len(rows), 'unk_targets': sum(r['target'] == UNK for r in rows),
                                 'document_ids': [d['id'] for d in self.documents if d['split'] == split]}
                         for split, rows in self.rows.items()},
                'timing': {'update_seconds': self.update_seconds, 'measured_effective_targets': self.measured_targets,
                           'effective_targets_per_second': self.measured_targets/self.update_seconds if self.update_seconds else None,
                           'scope': 'synchronized end-to-end updates including Python batching, transfer, loss logging, backward and step; excludes evaluation/warmup/save; resumed run timing covers only the resumed segment'},
                'cuda_peak_allocated_bytes': torch.cuda.max_memory_allocated(self.device) if self.device.type == 'cuda' else None,
                'cuda_peak_reserved_bytes': torch.cuda.max_memory_reserved(self.device) if self.device.type == 'cuda' else None,
                'memory_scope': 'CUDA allocator peak since post-warmup reset, includes subsequent evaluation; CPU values are null, not zero GPU usage',
                'evaluation_scope': 'one valid target per anchor; original Lab30 validation and test are now seen development material; no unseen test',
                'no_scaler_or_scheduler': 'bf16 or fp32 only, fixed LR; no fp16 GradScaler/scheduler state to invent'}


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def save(directory, trainer, report):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / 'report.json', report)
    with (directory / 'last.pt').open('xb') as stream:
        torch.save(trainer.checkpoint(), stream)
    with (directory / 'evaluation.csv').open('x', encoding='utf-8', newline='') as stream:
        fields = ['step', 'split', 'nll_sum', 'targets', 'mean_nll', 'ppl', 'unk_targets', 'unk_fraction']
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in trainer.evaluations:
            for split in ('train', 'development'):
                writer.writerow({'step': row['step'], 'split': split, **row[split]})
    write_json(directory / 'sha256.json', {p.name: sha(p) for p in sorted(directory.iterdir()) if p.is_file()})


def load(path):
    return torch.load(Path(path), map_location='cpu', weights_only=True)


def compare(output=None):
    pre = json.loads((HERE / 'configs/predeclared.json').read_text(encoding='utf-8'))
    if sha(DATA) != pre['data_sha256']:
        raise ValueError('data no longer matches predeclared experiment')
    if output is not None:
        output = Path(output).resolve()
        output.mkdir(parents=True, exist_ok=False)
    reports = []
    for filename in ('context8.json', 'context32.json'):
        path = HERE / 'configs' / filename
        if sha(path) != pre['configs'][filename]:
            raise ValueError('configuration no longer matches predeclared experiment')
        trainer = Trainer(read_config(path))
        trainer.start()
        trainer.warmup()
        trainer.train_until(trainer.config.steps)
        report = trainer.report()
        reports.append(report)
        if output is not None:
            save(output / path.stem, trainer, report)
    a, b = reports
    paired = {'same_initial_parameters': a['initial_parameter_hash'] == b['initial_parameter_hash'],
              'same_update_target_indices': [r['indices'] for r in a['history']] == [r['indices'] for r in b['history']],
              'same_effective_counts': [r['valid_targets'] for r in a['history']] == [r['valid_targets'] for r in b['history']],
              'same_parameter_count': a['parameters'] == b['parameters'],
              'only_config_change_is_history_limit': all(a['config'][k] == b['config'][k] for k in a['config'] if k != 'history_limit')}
    if not all(paired.values()):
        raise AssertionError(paired)
    result = {'predeclared': pre, 'paired_checks': paired,
              'arms': [{'history_limit': r['config']['history_limit'], 'best': r['best'], 'final': r['evaluations'][-1],
                        'initial_parameter_hash': r['initial_parameter_hash'], 'timing': r['timing']} for r in reports],
              'scope': 'fixed CPU single-target-anchor development comparison, not an unseen-test or Lab30 before/after result'}
    if output is not None:
        write_json(output / 'comparison.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=HERE / 'configs/context32.json')
    parser.add_argument('--device', default=None, help='cpu (default for new runs) or cuda:N')
    parser.add_argument('--precision', choices=['fp32', 'bf16'], default=None)
    parser.add_argument('--until-step', type=int)
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--compare', action='store_true', help='run the predeclared CPU pair')
    args = parser.parse_args()
    try:
        if args.output is not None and args.output.exists():
            raise ValueError('output directory already exists; choose a new path')
        if args.compare:
            if args.resume or args.device or args.precision or args.until_step is not None:
                raise ValueError('--compare uses the fixed CPU pair; do not combine device/precision/resume/partial flags')
            result = compare(args.output)
        else:
            trainer = (Trainer.restore(load(args.resume), args.device, args.precision) if args.resume
                       else Trainer(read_config(args.config), args.device or 'cpu', args.precision or 'fp32'))
            if not args.resume:
                trainer.start()
            trainer.warmup()
            trainer.train_until(trainer.config.steps if args.until_step is None else args.until_step)
            report = trainer.report()
            if args.output:
                save(args.output, trainer, report)
            result = {key: report[key] for key in ('runtime', 'step', 'parameters', 'best', 'timing',
                                                  'cuda_peak_allocated_bytes', 'cuda_peak_reserved_bytes')}
            result['last_evaluation'] = report['evaluations'][-1]
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f'Lab32 error: {exc}\n')


if __name__ == '__main__':
    main()
