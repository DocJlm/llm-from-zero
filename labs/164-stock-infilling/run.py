"""Fit four small CPU count models and save held-out predictions in a new directory."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from experiment import BOS, END, FORMATS, MID, PRE, SUF, Counts, cards, generate, prompt, score, sequence, split_parents

PLANS = {'ordinary': ['ar'], 'prefix-first': ['psm'], 'suffix-first': ['spm'],
         'mixed': ['ar', 'psm', 'ar', 'spm']}


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode())


def run(out):
    groups = split_parents()
    train = cards(groups['train'])
    vocabulary = {BOS, PRE, SUF, MID, END}
    for card in train:
        vocabulary.update(sequence(card, 'ar'))
    out.mkdir(parents=True, exist_ok=False)
    write_json(out/'split.json', groups)
    results = {}
    with (out/'predictions.jsonl').open('x', encoding='utf8', newline='\n') as stream:
        for name, cycle in PLANS.items():
            model = Counts(vocabulary)
            trained_formats = Counter()
            for rank, parent in enumerate(groups['train']):
                mode = cycle[rank % len(cycle)]
                for card in cards([parent]):
                    model.fit(sequence(card, mode))
                    trained_formats[mode] += 1
            measurements = []
            for split in ('dev', 'test'):
                for mode in FORMATS:
                    totals = Counter()
                    middle_nll = 0.0
                    ordinary_nll = 0.0
                    ordinary_tokens = 0
                    for card in cards(groups[split]):
                        history = prompt(card, mode)
                        first = model.predict(history)
                        middle_nll += model.nll(history, card.symbol)
                        doc = sequence(card, 'ar')
                        ordinary_nll += sum(model.nll(doc[:i], doc[i]) for i in range(1, len(doc)))
                        ordinary_tokens += len(doc)-1
                        row = {'model': name, 'split': split, 'format': mode, 'parent': card.parent,
                               'event': card.event, 'first': first, 'target': card.symbol}
                        totals['examples'] += 1
                        totals['first_symbol_correct'] += first == card.symbol
                        if mode != 'ar':
                            span, stopped = generate(model, history, 4)
                            marks = score(card, ''.join(span))
                            row.update(span=span, ended=stopped, **marks)
                            totals['ended'] += stopped
                            totals['exact_and_ended'] += stopped and marks['exact']
                            totals['behavior_and_ended'] += stopped and marks['behavior']
                        stream.write(json.dumps(row, ensure_ascii=False) + '\n')
                    measurements.append({'split': split, 'format': mode, **totals,
                                         'middle_first_nats': middle_nll / totals['examples'],
                                         'ordinary_nats_per_target': ordinary_nll / ordinary_tokens})
            results[name] = {'training_documents': sum(trained_formats.values()), 'formats': dict(trained_formats),
                             'target_positions': model.table[()].total(), 'context_keys': len(model.table),
                             'measurements': measurements}
    write_json(out/'summary.json', {'vocabulary': sorted(vocabulary), 'max_history_tokens': 2,
               'alpha': 0.1, 'generation_limit': 4, 'models': results})
    files = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.is_file()}
    write_json(out/'manifest.json', {'outputs': files, 'sources': {
        name: sha256((Path(__file__).parent/name).read_bytes()).hexdigest() for name in ['experiment.py','run.py']}})
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.out)
    print('Saved split, 1152 held-out format predictions, summary and hashes to', args.out)
