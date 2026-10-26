"""Independent exhaustive truth-table reference. Never imported by search."""
from itertools import product

def truth_reference(world, target):
    atoms = 'ABCDEFGH'
    models, counterexamples = 0, []
    for bits in product((False, True), repeat=8):
        env = dict(zip(atoms, bits))
        if any(not env[a] for a in world['facts']):
            continue
        if any(all(env[a] for a in rule['if']) and not env[rule['then']] for rule in world['rules']):
            continue
        models += 1
        if not env[target]:
            counterexamples.append(list(bits))
    if models == 0:
        raise ValueError('Positive Horn rules and positive facts must have a model')
    return {'entailed': not counterexamples, 'models': models,
            'countermodel': counterexamples[0] if counterexamples else None,
            'assignments_examined': 256}
