"""Input-only model loading and decoding; no generator, training or evaluator imports."""
import hashlib
import json
from pathlib import Path
import torch
from reservation_io import Vocabulary, prompt
from reservation_model import Translator, state_digest


def pad(rows):
    if not rows or any(not row for row in rows):
        raise ValueError('empty token batch')
    result = torch.zeros(len(rows), max(map(len, rows)), dtype=torch.long)
    for i, row in enumerate(rows):
        result[i, :len(row)] = torch.tensor(row, dtype=torch.long)
    return result


def inputs_tensor(rows, vocab):
    keys = [(r['id'], r['instruction_lang']) for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError('duplicate input identity')
    return pad([vocab.encode(prompt(r), 192) for r in rows])


def load_bundle(path):
    bundle = torch.load(path, map_location='cpu', weights_only=True)
    if bundle.get('format') != 'reservation-neural-1':
        raise ValueError('unsupported bundle')
    vocab = Vocabulary(bundle['vocabulary'])
    if len(vocab.tokens) != bundle['architecture']['vocabulary_size']:
        raise ValueError('vocabulary/architecture mismatch')
    if state_digest(bundle['state']) != bundle['state_digest']:
        raise ValueError('model state digest mismatch')
    model = Translator(bundle['architecture']); model.load_state_dict(bundle['state'], strict=True); model.eval()
    return model, vocab, bundle


def translate(model, vocab, rows, max_new_tokens=127):
    source = inputs_tensor(rows, vocab)
    generated, ended = model.generate(source, max_new_tokens=max_new_tokens)
    result = []
    for row, ids, done in zip(rows, generated.tolist(), ended.tolist()):
        text = vocab.decode(ids)
        result.append({'id': row['id'], 'instruction_lang': row['instruction_lang'],
                       'response': text if done else None, 'raw_response': text,
                       'generation_status': 'eos' if done else 'budget_exhausted',
                       'generated_tokens': next((i for i, t in enumerate(ids[1:], 1) if t == 2), len(ids)-1)})
    return result
