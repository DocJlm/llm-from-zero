"""Original small route-proposal encoder/decoder; no environment or truth imports."""
import hashlib, math
from collections import Counter
import torch
from torch import nn
from route_io import SYMBOLS, validate_task

VOCAB = ('PAD', 'NODES', 'EDGES', 'START', 'GOAL', 'PICK1', 'PICK2', 'BUDGET', *SYMBOLS, *map(str, range(1, 65)))
VOCAB_ID = {s: i for i, s in enumerate(VOCAB)}
ACTIONS = (*SYMBOLS, 'STOP')
BOS, TARGET_PAD = 11, 12
ARCH = {'d_model': 64, 'encoder_layers': 2, 'decoder_layers': 2, 'heads': 4, 'feedforward': 256,
        'dropout': 0., 'input_limit': 256, 'action_limit': 64, 'source_vocab': len(VOCAB), 'actions': 11}


def encode_task(task):
    validate_task(task)
    # ID, shortest route and hidden family identity never enter the encoder.
    tokens = ['NODES', *sorted(task['nodes']), 'EDGES']
    tokens += [x for edge in sorted(task['edges']) for x in edge]
    tokens += ['START', task['start'], 'GOAL', task['goal'], 'PICK1', task['waypoints'][0],
               'PICK2', task['waypoints'][1], 'BUDGET', str(task['max_actions'])]
    if len(tokens) > ARCH['input_limit']:
        raise ValueError('input length exceeds registered limit')
    return [VOCAB_ID[x] for x in tokens]


def pad(rows, fill):
    if not rows or any(not row for row in rows):
        raise ValueError('empty tensor row')
    out = torch.full((len(rows), max(map(len, rows))), fill, dtype=torch.long)
    for i, row in enumerate(rows): out[i, :len(row)] = torch.tensor(row, dtype=torch.long)
    return out


def tensors(tasks, actions):
    encoded = [encode_task(t) for t in tasks]
    if len(tasks) != len(actions) or any(not a or len(a) > ARCH['action_limit'] for a in actions):
        raise ValueError('actions length')
    labels = [[ACTIONS.index(x) for x in a] for a in actions]
    return pad(encoded, 0), pad([[BOS]+a[:-1] for a in labels], TARGET_PAD), pad(labels, -100)


def support(tasks):
    # Only the declared action alphabet is masked, never graph edges or pickups.
    return torch.tensor([[a in t['nodes'] or a == 'STOP' for a in ACTIONS] for t in tasks], dtype=torch.bool)


def log_distribution(logits, tasks):
    mask = support(tasks)[:, None, :]
    return logits.masked_fill(~mask, -torch.inf).log_softmax(-1)


def state_hash(state):
    h = hashlib.sha256()
    for name, value in sorted(state.items()):
        v = value.detach().cpu().contiguous()
        h.update(name.encode()); h.update(str(v.dtype).encode()); h.update(str(tuple(v.shape)).encode()); h.update(v.numpy().tobytes())
    return h.hexdigest()


class RouteNet(nn.Module):
    def __init__(self, kind='actor'):
        super().__init__()
        if kind not in ('actor', 'critic'): raise ValueError('kind')
        self.kind = kind; self.calls = Counter(); d = ARCH['d_model']
        self.source = nn.Embedding(len(VOCAB), d, padding_idx=0)
        self.target = nn.Embedding(13, d, padding_idx=TARGET_PAD)
        self.source_position = nn.Embedding(256, d); self.target_position = nn.Embedding(64, d)
        enc = nn.TransformerEncoderLayer(d, 4, 256, 0., activation='gelu', batch_first=True, norm_first=True)
        dec = nn.TransformerDecoderLayer(d, 4, 256, 0., activation='gelu', batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc, 2, nn.LayerNorm(d), enable_nested_tensor=False)
        self.decoder = nn.TransformerDecoder(dec, 2, nn.LayerNorm(d))
        self.head = nn.Linear(d, 11 if kind == 'actor' else 1)
        for p in self.parameters():
            if p.ndim > 1: nn.init.xavier_uniform_(p)
        with torch.no_grad(): self.source.weight[0].zero_(); self.target.weight[TARGET_PAD].zero_()

    def encode(self, source):
        if source.ndim != 2 or source.dtype != torch.long or not 1 <= source.shape[1] <= 256 or bool(source.eq(0).all(1).any()):
            raise ValueError('source shape or padding')
        if bool(((source < 0) | (source >= len(VOCAB))).any()): raise ValueError('source token')
        self.calls['encoder_calls'] += 1; self.calls['encoder_rows'] += len(source)
        mask = source.eq(0)
        x = self.source(source)*math.sqrt(64) + self.source_position(torch.arange(source.shape[1]))
        return self.encoder(x, src_key_padding_mask=mask), mask

    def decode(self, prefix, memory, mask):
        if prefix.ndim != 2 or prefix.dtype != torch.long or not 1 <= prefix.shape[1] <= 64 or not bool(prefix[:, 0].eq(BOS).all()):
            raise ValueError('prefix shape/BOS')
        if bool(((prefix < 0) | (prefix > TARGET_PAD)).any()): raise ValueError('target token')
        self.calls['decoder_calls'] += 1; self.calls['decoder_rows'] += len(prefix)
        self.calls['decoder_prefix_tokens'] += int(prefix.ne(TARGET_PAD).sum())
        size = prefix.shape[1]
        causal = torch.ones((size, size), dtype=torch.bool).triu(1)
        x = self.target(prefix)*math.sqrt(64) + self.target_position(torch.arange(size))
        h = self.decoder(x, memory, tgt_mask=causal, tgt_key_padding_mask=prefix.eq(TARGET_PAD), memory_key_padding_mask=mask)
        y = self.head(h)
        return y if self.kind == 'actor' else y.squeeze(-1)

    def forward(self, source, prefix):
        self.calls['forward_calls'] += 1
        memory, mask = self.encode(source)
        return self.decode(prefix, memory, mask)


@torch.no_grad()
def generate(model, task, rng=None, greedy=False):
    if model.kind != 'actor' or (rng is None and not greedy): raise ValueError('sampling contract')
    source = pad([encode_task(task)], 0); memory, mask = model.encode(source)
    prefix = [BOS]; actions = []; logprobs = []
    for _ in range(task['max_actions']):
        lp = log_distribution(model.decode(torch.tensor([prefix]), memory, mask), [task])[0, -1]
        if not bool(torch.isfinite(lp[support([task])[0]]).all()): raise ValueError('non-finite sampling probability')
        token = int(lp.argmax()) if greedy else int(torch.multinomial(lp.exp(), 1, generator=rng))
        actions.append(ACTIONS[token]); logprobs.append(float(lp[token])); prefix.append(token)
        model.calls['sampled_tokens' if not greedy else 'greedy_tokens'] += 1
        if token == 10: break
    return {'actions': actions, 'logprobs': logprobs, 'termination': 'stop' if actions[-1] == 'STOP' else 'budget'}
