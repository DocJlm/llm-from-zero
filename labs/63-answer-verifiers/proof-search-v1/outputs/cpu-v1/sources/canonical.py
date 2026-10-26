"""Exact renaming-invariant identity for these eight-vertex rule worlds."""
from itertools import permutations, product
from contracts import ATOMS, canonical_bytes, sha, validate_world

def canonical_world(world):
    validate_world(world)
    index = {a: i for i, a in enumerate(ATOMS)}
    facts = {index[a] for a in world['facts']}
    rules = [(tuple(index[a] for a in r['if']), index[r['then']]) for r in world['rules']]
    colors = [int(i in facts) for i in range(8)]
    while True:
        signatures = []
        for i in range(8):
            incoming = sorted(tuple(sorted(colors[p] for p in ps)) for ps, h in rules if h == i)
            outgoing = sorted((colors[h], tuple(sorted(colors[p] for p in ps if p != i)))
                              for ps, h in rules if i in ps)
            signatures.append((colors[i], tuple(incoming), tuple(outgoing)))
        mapping = {value: j for j, value in enumerate(sorted(set(signatures)))}
        refined = [mapping[s] for s in signatures]
        if len(set(refined)) == len(set(colors)):
            colors = refined
            break
        colors = refined
    classes = [[i for i in range(8) if colors[i] == color] for color in sorted(set(colors))]
    best = None
    for choices in product(*(permutations(group) for group in classes)):
        order = [i for group in choices for i in group]
        rename = {old: new for new, old in enumerate(order)}
        form = {'facts': sorted(rename[i] for i in facts),
                'rules': sorted([sorted(rename[p] for p in ps), rename[h]] for ps, h in rules)}
        encoded = canonical_bytes(form)
        if best is None or encoded < best[0]:
            best = (encoded, form)
    return best[1]

def world_id(world):
    return sha(canonical_world(world))
