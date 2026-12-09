"""Hold three authored cells fixed and enumerate the possible interactions for the fourth."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from compare_v1 import summarize, validate


BASE = Path(__file__).resolve().parent
KEYS = ('00', '10', '01', '11')
TARGET = 'interaction_difference_of_differences'


def enumerate_cell(data, hidden, examples=()):
    ids, parents, _ = validate(data)
    ids = sorted(ids)
    if ids != [f'Q{i}' for i in range(1, 9)] or hidden not in KEYS:
        raise ValueError('requires Q1 through Q8 and a single condition')
    if [parents[q] for q in ids] != ['P1']*2 + ['P2']*2 + ['P3']*4:
        raise ValueError('requires the original 2 + 2 + 4 groups')
    if any(len(s) != 8 or set(s) - {'0','1'} for s in examples):
        raise ValueError('each example must contain eight binary digits')
    known = [c for c in data['cells'] if f"{c['a']}{c['b']}" != hidden]
    totals = {name: Counter() for name in ('question','parent')}
    shown = {}
    for bits in product((0,1), repeat=8):
        code = ''.join(map(str,bits))
        candidate = dict(a=int(hidden[0]), b=int(hidden[1]), scores=dict(zip(ids,bits,strict=True)))
        hypothetical = dict(data, cells=known+[candidate])
        item = {}
        for mode, counts in totals.items():
            result = summarize(hypothetical,mode)
            interaction = result['contrasts'][TARGET]
            counts[Fraction(interaction)] += 1
            if code in examples:
                item[mode] = dict(mean=result['means'][hidden], interaction=interaction)
        if item:
            shown[code] = item
    report = {}
    for name, counts in totals.items():
        report[name] = dict(minimum=str(min(counts)), maximum=str(max(counts)),
                            zero=counts[0], counts={str(k):v for k,v in sorted(counts.items())})
    return dict(hidden=hidden, order=ids, number_of_completions=2**len(ids), examples=shown,
                scope='possible binary completions only, no probabilities or model results', **report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hide', choices=KEYS, default='11')
    parser.add_argument('--example', action='append', help='one hypothetical Q1 to Q8 vector, repeatable')
    args = parser.parse_args()
    data = json.loads((BASE/'author-table-v1.json').read_bytes())
    try:
        report = enumerate_cell(data,args.hide,args.example or ['11001111','11111100'])
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
