"""Independently reconstruct targets/NLL/baselines; replay the saved step 77.

Does not overwrite any run. --output may name a new JSON file.
"""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import tempfile
import subprocess
import sys

import torch
from torch.nn import functional as F

import train as lab

SAVED = lab.HERE / 'outputs/formal-20260920'


def close(actual, expected, tolerance=2e-11):
    if not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
        raise AssertionError((actual, expected))


def manual_forward(ids, state, config):
    """Functional reconstruction from saved tensors; no TinyDecoder.forward."""
    width, heads = config['width'], config['heads']
    x = F.embedding(ids, state['token_embedding.weight'])
    x = x + state['position_embedding.weight'][:ids.shape[1]]
    def linear(x, name):
        return F.linear(x, state[name + '.weight'], state.get(name + '.bias'))
    def norm(x, name):
        mean = x.mean(-1, keepdim=True)
        variance = ((x - mean)**2).mean(-1, keepdim=True)
        return (x - mean) / torch.sqrt(variance + config['eps']) * state[name + '.weight'] + state[name + '.bias']
    batch, length = ids.shape
    for index in range(config['layers']):
        base = f'blocks.{index}.'
        qkv = linear(norm(x, base + 'norm1'), base + 'attention.qkv')
        q, k, v = [part.reshape(batch, length, heads, width // heads).transpose(1, 2)
                   for part in qkv.chunk(3, -1)]
        scores = q @ k.transpose(-2, -1) / math.sqrt(width // heads)
        scores = scores.masked_fill(torch.ones(length, length, dtype=torch.bool).triu(1), -torch.inf)
        joined = (scores.softmax(-1) @ v).transpose(1, 2).reshape(batch, length, width)
        x = x + linear(joined, base + 'attention.out')
        hidden = linear(norm(x, base + 'norm2'), base + 'ffn.up')
        # Exact GELU definition instead of the model's functional.gelu call.
        hidden = hidden * 0.5 * (1 + torch.erf(hidden / math.sqrt(2)))
        x = x + linear(hidden, base + 'ffn.down')
    return linear(norm(x, 'final_norm'), 'head')


def independently_evaluate(documents, split, vocabulary, weights, config):
    lookup = {token: i for i, token in enumerate(vocabulary)}
    losses, known_losses, unknown_losses = [], [], []
    per_document = []
    with torch.no_grad():
        for document in documents:
            if document['split'] != split:
                continue
            sequence = [2] + [lookup.get(c, 1) for c in document['text']] + [3]
            document_losses = []
            for offset in range(0, len(sequence) - 1, config['context']):
                piece = sequence[offset:offset + config['context'] + 1]
                inputs = torch.tensor([piece[:-1]], dtype=torch.long)
                labels = torch.tensor(piece[1:], dtype=torch.long)
                logits = manual_forward(inputs, weights, config)[0]
                values = -(logits - torch.logsumexp(logits, dim=-1, keepdim=True))[torch.arange(len(labels)), labels]
                for target, loss in zip(labels.tolist(), values.tolist()):
                    losses.append(loss)
                    document_losses.append(loss)
                    (unknown_losses if target == 1 else known_losses).append(loss)
            per_document.append({'id': document['id'], 'targets': len(document_losses), 'nll_sum': math.fsum(document_losses)})
    return {'targets': len(losses), 'nll_sum': math.fsum(losses), 'mean_nll': math.fsum(losses)/len(losses),
            'unknown_targets': len(unknown_losses),
            'known_target_mean_nll': math.fsum(known_losses)/len(known_losses),
            'unknown_target_mean_nll': math.fsum(unknown_losses)/len(unknown_losses) if unknown_losses else None,
            'documents': per_document}


def verify(directory):
    directory = Path(directory).resolve()
    report = json.loads((directory / 'report.json').read_text(encoding='utf-8'))
    hashes = json.loads((directory / 'sha256.json').read_text(encoding='utf-8'))
    for filename, expected in hashes.items():
        assert lab.sha256(directory / filename) == expected, filename
    assert report['identity']['trainer_sha256'] == lab.sha256(lab.HERE / 'train.py')
    assert report['identity']['decoder_sha256'] == lab.sha256(lab.DECODER_PATH)
    assert report['identity']['data_sha256'] == lab.sha256(lab.DATA_PATH)
    documents = [json.loads(line) for line in lab.DATA_PATH.read_text(encoding='utf-8').splitlines()]
    vocabulary = ['<pad>', '<unk>', '<bos>', '<eos>'] + sorted(set(''.join(d['text'] for d in documents if d['split'] == 'train')))
    assert vocabulary == report['vocabulary']
    assert len(vocabulary) == 283
    lookup = {token: i for i, token in enumerate(vocabulary)}
    targets = {split: [token for doc in documents if doc['split'] == split
                       for token in [lookup.get(c, 1) for c in doc['text']] + [3]]
               for split in ('train', 'validation', 'test')}
    counts = Counter(targets['train'])
    denominator = len(targets['train']) + len(vocabulary)
    assert denominator == report['baselines']['denominator']
    for split, labels in targets.items():
        assert len(labels) == report['data'][split]['targets']
        assert labels.count(1) == report['data'][split]['unknown_targets']
        mean = math.fsum(math.log(denominator) - math.log(counts[label] + 1) for label in labels) / len(labels)
        close(mean, report['baselines']['splits'][split]['unigram_mean_nll'])
        close(math.log(len(vocabulary)), report['baselines']['splits'][split]['uniform_mean_nll'])
    last = lab.load_checkpoint(directory / 'last.pt')
    best = lab.load_checkpoint(directory / 'best-for-generation.pt')
    assert report['step'] == last['step'] == 200
    selected = min(report['evaluations'], key=lambda row: row['validation']['mean_nll'])
    assert selected['step'] == best['step'] == report['selected']['step'] == 60
    assert lab.equal_state(best['model'], last['best']['model'])
    recomputed = {}
    for tag, weights, split, expected in [
            ('last_train', last['model'], 'train', report['evaluations'][-1]['train']),
            ('last_validation', last['model'], 'validation', report['evaluations'][-1]['validation']),
            ('best_validation', best['model'], 'validation', selected['validation']),
            ('best_test', best['model'], 'test', report['selected']['test'])]:
        result = independently_evaluate(documents, split, vocabulary, weights, last['model_config'])
        close(result['nll_sum'], expected['nll_sum'])
        close(result['mean_nll'], expected['mean_nll'])
        assert result['targets'] == expected['targets']
        recomputed[tag] = result
    assert sum(p.numel() for p in last['model'].values()) == report['parameters'] == 44608
    close(report['raw_weight_gradient_two_moments_bytes'] / 2**20, 44608 * 8 * 4 / 2**20)
    with (directory / 'history.csv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 200
    for row, expected in zip(rows, report['history']):
        assert int(row['step']) == expected['step']
        close(float(row['batch_mean_nll_before_update']), expected['batch_mean_nll_before_update'])
        assert int(row['valid_targets']) == expected['valid_targets']
    assert sum(int(row['valid_targets']) for row in rows) == report['trained_target_presentations'] == 19550
    # Restore the ACTUAL saved step-77 file, not the audit's truth flags.
    split = lab.load_checkpoint(directory / 'step-77.pt')
    resumed = lab.Trainer.restore(split)
    resumed.train_until(200)
    restored = resumed.checkpoint()
    assert lab.equal_state(last, restored)
    # A second restoration from the same decoded object detects alias mutation.
    repeated = lab.Trainer.restore(split)
    repeated.train_until(78)
    close(repeated.history[-1]['batch_mean_nll_before_update'], report['history'][77]['batch_mean_nll_before_update'])
    # Missing-state demonstrations are checks, not model-selection candidates.
    missing = lab.Trainer.restore(split)
    missing.optimizer.state.clear()
    missing.train_until(78)
    expected78 = repeated.model.state_dict()
    without_optimizer = max(float((value - expected78[key]).abs().max()) for key, value in missing.model.state_dict().items())
    cursor = lab.Trainer.restore(split)
    cursor.stream.cursor = 0
    cursor.train_until(78)
    without_cursor = max(float((value - expected78[key]).abs().max()) for key, value in cursor.model.state_dict().items())
    assert without_optimizer > 0 and without_cursor > 0
    # The current model has no dropout: losing the global RNG has no direct
    # effect on its forward pass. The private permutation RNG is still required.
    stream = lab.BatchStream(5, 3, 7101)
    stream.next_indices()
    stream.next_indices()
    expected_order = stream.next_indices()
    faulty = lab.BatchStream(5, 3, 999)
    assert faulty.next_indices() != expected_order
    # Invoke the public CLI outside the repository, with an existing checkpoint.
    with tempfile.TemporaryDirectory() as directory_name:
        command = [sys.executable, '-X', 'utf8', str(lab.HERE / 'train.py'), '--resume',
                   str(directory / 'step-77.pt'), '--until-step', '78', '--output', 'new-run']
        process = subprocess.run(command, cwd=directory_name, capture_output=True, text=True, encoding='utf-8', check=True)
        cli = json.loads(process.stdout)
        assert cli['step'] == 78
        foreign_state = lab.load_checkpoint(Path(directory_name) / 'new-run/last.pt')
        assert lab.equal_state(repeated.checkpoint(), foreign_state)
        rejected = subprocess.run(command, cwd=directory_name, capture_output=True, text=True, encoding='utf-8')
        assert rejected.returncode == 2 and 'already exists' in rejected.stderr
    return {'status': 'passed', 'run': str(directory), 'report_sha256': lab.sha256(directory / 'report.json'),
            'checks': ['all file SHA256', 'train-only vocabulary', 'independent target reconstruction',
                       'unigram/uniform arithmetic', 'manual functional decoder and logsumexp NLL',
                       'selected step and best state', 'CSV and 19550 target presentations',
                       'saved 77+123 full checkpoint equality', 'repeated restore',
                       'missing optimizer/cursor divergent parameters', 'foreign-cwd public CLI', 'reject output overwrite'],
            'independently_recomputed': recomputed,
            'missing_state_max_parameter_difference_after_one_step': {'optimizer': without_optimizer, 'cursor': without_cursor},
            'scope': 'CPU fixed version; manual forward/NLL is independently coded; resume reuses public Trainer; no GPU or external evaluation'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=SAVED)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify(args.run)
    if args.output:
        lab.write_json(args.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
