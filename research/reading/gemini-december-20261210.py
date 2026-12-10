"""Recheck the snapshot and score the chapter's small directed graph, offline."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

FILE = Path(__file__)
ROOT = FILE.resolve().parents[2]
EDGES = [('A', 'B'), ('A', 'C'), ('B', 'D'), ('C', 'D'), ('C', 'E'), ('E', 'A')]


def at_depth(start, edges, depth):
    seen = {start}
    layer = {start}
    for _ in range(depth):
        layer = {target for origin, target in edges if origin in layer} - seen
        seen.update(layer)
    return layer


def score(answer, gold):
    correct = len(answer & gold)
    precision = Fraction(correct, len(answer))
    recall = Fraction(correct, len(gold))
    f1 = Fraction(2 * correct, len(answer) + len(gold))
    return dict(answer=sorted(answer), precision=str(precision), recall=str(recall), f1=str(f1),
                exact=answer == gold)


def run():
    manifest = json.loads((ROOT/'research/manifests/gemini-december-20261210.json').read_bytes())
    for entry in manifest['files']:
        data = (ROOT/manifest['cache']/entry['file']).read_bytes()
        assert len(data) == entry['bytes'] and sha256(data).hexdigest() == entry['sha256']
    layers = [at_depth('A', EDGES, depth) for depth in range(4)]
    assert layers == [{'A'}, {'B','C'}, {'D','E'}, set()]
    gold = layers[2]
    answers = [score(answer, gold) for answer in [{'D'}, {'B','D'}, {'E','D'}]]
    assert [a['f1'] for a in answers] == ['2/3','1/2','1']
    assert [a['exact'] for a in answers] == [False, False, True]
    return dict(edges=EDGES, layers=[sorted(nodes) for nodes in layers], cases=answers,
                scope='原创五节点图的精确层数和节点集合评分。未运行官方 200 题或调用模型。')


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
