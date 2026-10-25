"""Original bounded encoder-decoder. No renderer, truth or scorer dependency."""
from collections import Counter
import hashlib
import math
import torch
from torch import nn


def architecture(kind, vocabulary_size):
    if kind not in {'student', 'teacher'}:
        raise ValueError('architecture must be student or teacher')
    d = 128 if kind == 'student' else 256
    return {'kind': kind, 'vocabulary_size': vocabulary_size, 'd_model': d,
            'layers': 2 if kind == 'student' else 4, 'heads': 4 if kind == 'student' else 8,
            'feedforward': 4*d, 'dropout': .1, 'input_limit': 192, 'target_limit': 128}


def state_digest(state):
    h = hashlib.sha256()
    for name, value in sorted(state.items()):
        value = value.detach().cpu().contiguous()
        h.update(name.encode()); h.update(str(value.dtype).encode()); h.update(str(tuple(value.shape)).encode())
        h.update(value.numpy().tobytes())
    return h.hexdigest()


class Translator(nn.Module):
    def __init__(self, config):
        super().__init__()
        expected = architecture(config['kind'], config['vocabulary_size'])
        if config != expected or type(config['vocabulary_size']) is not int or config['vocabulary_size'] < 5:
            raise ValueError('unsupported architecture contract')
        self.config = dict(config); self.calls = Counter()
        d = config['d_model']; v = config['vocabulary_size']
        self.words = nn.Embedding(v, d, padding_idx=0)
        self.source_position = nn.Embedding(config['input_limit'], d)
        self.target_position = nn.Embedding(config['target_limit'], d)
        enc = nn.TransformerEncoderLayer(d, config['heads'], config['feedforward'], config['dropout'],
                                         activation='gelu', batch_first=True, norm_first=True)
        dec = nn.TransformerDecoderLayer(d, config['heads'], config['feedforward'], config['dropout'],
                                         activation='gelu', batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc, config['layers'], nn.LayerNorm(d), enable_nested_tensor=False)
        self.decoder = nn.TransformerDecoder(dec, config['layers'], nn.LayerNorm(d))
        self.output = nn.Linear(d, v, bias=False)
        # Encoder/Decoder clone their seed layer; explicitly initialize each matrix separately.
        for parameter in self.parameters():
            if parameter.ndim > 1:
                nn.init.xavier_uniform_(parameter)
        with torch.no_grad():
            self.words.weight[0].zero_()

    def check_ids(self, ids, limit):
        if ids.ndim != 2 or ids.dtype != torch.long or not 0 < ids.shape[1] <= limit or ids.shape[0] < 1:
            raise ValueError('invalid token tensor shape, dtype or length')
        if bool((ids < 0).any()) or bool((ids >= self.config['vocabulary_size']).any()) or bool((ids != 0).sum(1).eq(0).any()):
            raise ValueError('invalid token id or all-padding row')

    def encode(self, source):
        self.check_ids(source, self.config['input_limit'])
        mask = source.eq(0)
        embedded = self.words(source)*math.sqrt(self.config['d_model']) + self.source_position(torch.arange(source.shape[1], device=source.device))
        self.calls['encoder_calls'] += 1; self.calls['encoder_rows'] += source.shape[0]
        self.calls['encoder_tokens'] += int((~mask).sum())
        return self.encoder(embedded, src_key_padding_mask=mask), mask

    def decode(self, prefix, memory, memory_padding):
        self.check_ids(prefix, self.config['target_limit'])
        if not bool(prefix[:, 0].eq(1).all()):
            raise ValueError('decoder prefix must begin with BOS')
        size = prefix.shape[1]
        embedded = self.words(prefix)*math.sqrt(self.config['d_model']) + self.target_position(torch.arange(size, device=prefix.device))
        # PyTorch Transformer boolean mask: True means blocked.
        causal = torch.ones(size, size, device=prefix.device, dtype=torch.bool).triu(1)
        self.calls['decoder_calls'] += 1; self.calls['decoder_rows'] += prefix.shape[0]
        self.calls['decoder_prefix_tokens'] += int(prefix.ne(0).sum())
        result = self.decoder(embedded, memory, tgt_mask=causal, tgt_key_padding_mask=prefix.eq(0), memory_key_padding_mask=memory_padding)
        return self.output(result)

    def forward(self, source, prefix):
        self.calls['forward_calls'] += 1
        memory, mask = self.encode(source)
        return self.decode(prefix, memory, mask)

    @torch.no_grad()
    def generate(self, source, max_new_tokens=127, sample=False, generator=None):
        if type(max_new_tokens) is not int or not 1 <= max_new_tokens < self.config['target_limit']:
            raise ValueError('generation budget exceeds target contract')
        if sample and generator is None:
            raise ValueError('sampling requires explicit RNG')
        previous = self.training; self.eval()
        try:
            memory, mask = self.encode(source)
            prefix = torch.ones(source.shape[0], 1, dtype=torch.long, device=source.device)
            ended = torch.zeros(source.shape[0], dtype=torch.bool, device=source.device)
            for _ in range(max_new_tokens):
                logits = self.decode(prefix, memory, mask)[:, -1, 2:]  # exclude PAD/BOS
                token = (torch.multinomial(logits.softmax(-1), 1, generator=generator).squeeze(1) if sample else logits.argmax(-1)) + 2
                token = torch.where(ended, torch.zeros_like(token), token)
                self.calls['generated_tokens'] += int((~ended).sum())
                prefix = torch.cat([prefix, token[:, None]], dim=1)
                ended |= token.eq(2)
                if bool(ended.all()):
                    break
            return prefix, ended
        finally:
            self.train(previous)


def token_loss(student_logits, labels, teacher_logits=None):
    """Sum, then divide once over all non-padding target tokens in a global batch."""
    if labels.shape != student_logits.shape[:2] or labels.dtype != torch.long:
        raise ValueError('target shape/dtype mismatch')
    valid = labels.ne(0)
    if bool(valid.sum(1).eq(0).any()) or bool((labels[valid] < 2).any()) or bool((labels[valid] >= student_logits.shape[-1]).any()):
        raise ValueError('every row needs valid target tokens; no all-masked targets')
    if teacher_logits is None:
        values = torch.nn.functional.cross_entropy(student_logits.transpose(1, 2), labels, ignore_index=0, reduction='none')
    else:
        if teacher_logits.shape != student_logits.shape or teacher_logits.requires_grad:
            raise ValueError('teacher must be detached and have the same vocabulary')
        # Both rollout policies exclude PAD/BOS. Compare distributions on that same support.
        lp = student_logits[..., 2:].log_softmax(-1)
        lq = teacher_logits[..., 2:].log_softmax(-1)
        values = (lp.exp()*(lp-lq)).sum(-1)
    count = int(valid.sum())
    total = values.masked_select(valid).sum()
    if not bool(torch.isfinite(total)):
        raise ValueError('non-finite loss')
    return total, count
