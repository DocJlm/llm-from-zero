"""Remove similar training cards, rebuild a nearest-neighbor index, and keep the test cards fixed."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def similarity(a, b):
    left, right = set(a['words']), set(b['words'])
    return Fraction(len(left & right), len(left | right))


def predict(index, card):
    if not index:
        return None
    # A stable tie rule avoids making predictions depend on the iteration order.
    match = min(index, key=lambda t: (-similarity(t, card), t['id']))
    return match['shelf']


def compare(cards, threshold):
    training, evaluation = cards['training'], cards['evaluation']
    near = {e['id']: sorted(t['id'] for t in training if similarity(t,e)>=threshold) for e in evaluation}
    removed = {tid for neighbors in near.values() for tid in neighbors}
    reduced = [t for t in training if t['id'] not in removed]
    rows = []
    for e in evaluation:
        before,after = predict(training,e),predict(reduced,e)
        rows.append(dict(id=e['id'],neighbors=near[e['id']],gold=e['shelf'],before=before,after=after,
                         before_correct=before==e['shelf'],after_correct=after==e['shelf']))
    groups = {}
    for name, subset in [('similar',[r for r in rows if r['neighbors']]),
                         ('other',[r for r in rows if not r['neighbors']]), ('all',rows)]:
        groups[name] = dict(total=len(subset),before=sum(r['before_correct'] for r in subset),
                            after=sum(r['after_correct'] for r in subset))
    return dict(threshold=str(threshold),removed=sorted(removed),groups=groups,cards=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--threshold',type=Fraction,default=Fraction(3,5),help='minimum Jaccard similarity, e.g. 3/5')
    args=parser.parse_args()
    if not 0<=args.threshold<=1:
        parser.error('Threshold must be between 0 and 1.')
    data=json.loads(Path(__file__).with_name('cards.json').read_bytes())
    print(json.dumps(compare(data,args.threshold),ensure_ascii=False,indent=2))
