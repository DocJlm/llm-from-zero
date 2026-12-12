"""Three keyword choices. No external packages, model, network or historical script."""
import argparse
from fractions import Fraction
from itertools import permutations
import json
from pathlib import Path

WORDS = ('LIKE', 'MY', 'IF')
SCENES = {
    'exhibit': 'VISITORS LIKE MY EXHIBIT IF IT OPENS EARLY',
    'badge': 'IF MY BADGE BREAKS',
    'drawing': 'THIS EXHIBIT IS LIKE MY DRAWING',
}
# Original prompts. These are a teaching device, not historical machine replies.
PROMPTS = {
    'MY': ('你说的“{}”在哪儿？', '“{}”有什么特别的？', '你什么时候会提到“{}”？'),
    'IF': ('如果“{}”发生了，你会怎么做？', '你怎么知道“{}”有可能发生？'),
    'LIKE': ('它和“{}”哪里像？', '它和“{}”哪里不同？'),
    'NONE': ('可以换个说法吗？',),
}


def trace(keys, matches, my=2, sort_all=False):
    if my not in (2, 5) or len(set(keys)) != len(keys) or not set(keys) <= set(WORDS):
        raise ValueError('Use MY rank 2 or 5 and distinct supported keywords.')
    rank = {'LIKE': 10, 'MY': my, 'IF': 3}
    queue, steps = [], []
    for key in keys:
        if sort_all:
            queue = sorted(queue + [key], key=rank.get, reverse=True)
        elif not queue or rank[key] > rank[queue[0]]:
            queue.insert(0, key)
        else:
            queue.append(key)
        steps.append(queue.copy())
    rejected = []
    if queue and queue[0] == 'LIKE' and not matches:
        rejected.append(queue.pop(0))
    return {'steps': steps, 'rejected': rejected, 'winner': queue[0] if queue else 'NONE'}


def experiment():
    # A structural test universe. No English sentences are inferred from permutations.
    for size in range(1, 4):
        for keys in permutations(WORDS, size):
            for matches in ((False, True) if 'LIKE' in keys else (False,)):
                row = {'keys': list(keys), 'matches': matches}
                for rank in (2, 5):
                    for label, sort_all in [('stack', False), ('sort', True)]:
                        row[label + str(rank)] = trace(keys, matches, rank, sort_all)['winner']
                yield row


def compare(rows, field, workers):
    chunks = [rows[i::workers] for i in range(workers)]
    totals = [(sum(r[field] != r['stack2'] for r in c), len(c)) for c in chunks]
    errors = sum(e for e, _ in totals)
    return dict(mismatches=errors, total=sum(n for _, n in totals), parts=totals,
                mean_of_rates=str(sum(Fraction(e, n) for e, n in totals)/workers))


def run(scene, my=2, sort_all=False, turns=4):
    tokens = SCENES[scene].split()
    keys = [t for t in tokens if t in WORDS]
    matches = 'LIKE' in keys and any(t in ('AM','IS','ARE','WAS') for t in tokens[:tokens.index('LIKE')])
    choice = trace(keys, matches, my, sort_all)
    key = choice['winner']
    # Only the three fixed inputs are supported. Preserve the original token order.
    tail = ' '.join('YOUR' if t == 'MY' else t for t in tokens[tokens.index(key)+1:]) if key != 'NONE' else ''
    prompts = PROMPTS[key]
    replies = [dict(slot=i % len(prompts)+1, text=prompts[i % len(prompts)].format(tail)) for i in range(turns)]
    return dict(scene=scene, text=SCENES[scene], my=my, sort_all=sort_all, matches=matches,
                **choice, tail=tail, replies=replies)


def report():
    rows = list(experiment())
    return dict(cases=rows, comparisons={field:{str(w):compare(rows, field, w) for w in (1,2,4,8)}
                for field in ('sort2','stack5','sort5')}, sessions=[
                    run(scene, rank, order) for scene in SCENES for rank in (2,5) for order in (False,True)])


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2)+'\n').encode('utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', choices=SCENES)
    parser.add_argument('--my', type=int, choices=[2,5], default=2)
    parser.add_argument('--sort', action='store_true')
    parser.add_argument('--check', action='store_true')
    args=parser.parse_args()
    if args.scene and args.check:
        parser.error('Use --check on the complete experiment.')
    if not args.scene and (args.sort or args.my != 2):
        parser.error('--sort and --my require --scene.')
    if args.check:
        if encode(report()) != Path(__file__).with_name('observed.json').read_bytes():
            raise SystemExit('Mismatch. Inspect the input and the recorded results.')
        print('OK: 26 structures, 12 sessions, 4 shard counts')
    else:
        import sys
        sys.stdout.buffer.write(encode(run(args.scene,args.my,args.sort) if args.scene else report()))
