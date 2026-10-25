"""Original test-only numeric/identifier interventions; never imported by inference."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from reservation_data import make_pair, write_jsonl
from reservation_io import read_jsonl


def build_pairs(base, out):
    base, out = Path(base), Path(out)
    inputs = read_jsonl(base / 'test/inputs.jsonl')
    truth = read_jsonl(base / 'test/truth.jsonl')
    by_truth = {(t['id'], t['instruction_lang']): t for t in truth}
    paired_inputs, paired_truth, pairs = [], [], []
    # First balanced block: 2 directions x 4 modes. Fixed before any model evaluation.
    if len(inputs) < 8:
        raise ValueError('at least eight test inputs required')
    for index, inp in enumerate(inputs[:8]):
        original = by_truth[(inp['id'], inp['instruction_lang'])]
        for field in ['quantity', 'object_id']:
            pair_id = f'intervention-{index:02d}-{field}'
            keys = []
            for arm in ['before', 'after']:
                slots = copy.deepcopy(original['slots'])
                if arm == 'after':
                    if field == 'quantity':
                        slots[field] = 1 + slots[field] % 24
                    else:
                        old = slots[field]
                        slots[field] = ('{pass_id}' if old == '{booking_id}' else '{booking_id}') if old.startswith('{') else f'R{(int(old[1:])+1)%100:02d}'
                key = pair_id + '-' + arm
                x, y = make_pair(slots, inp['direction'], original['mode'], original['source_variant'], original['target_variant'], key)
                y['ood_slice'] = 'counterfactual_test'
                paired_inputs.append(x)
                paired_truth.append(y)
                keys.append({'id': key, 'instruction_lang': x['instruction_lang']})
            pairs.append({'pair_id': pair_id, 'changed_slot': field, 'before': keys[0], 'after': keys[1], 'semantic_group': original['semantic_group']})
    out.mkdir(parents=True, exist_ok=False)
    for name, rows in [('inputs', paired_inputs), ('truth', paired_truth), ('pairs', pairs)]:
        write_jsonl(out / (name + '.jsonl'), rows)
    manifest = {'version': 'reservation-interventions-1', 'base': 'data-v2/full test first balanced block',
                'rows': len(paired_inputs), 'pairs': len(pairs), 'scope': 'test-only diagnostic controls; no model output or training target',
                'files': [{'path': p.name, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size} for p in sorted(out.glob('*.jsonl'))]}
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(build_pairs(args.base, args.out), ensure_ascii=False))
