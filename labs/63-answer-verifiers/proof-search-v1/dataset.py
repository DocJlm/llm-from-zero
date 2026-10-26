"""Deterministic original worlds; isomorphic renamings share one split."""
import random
from canonical import world_id
from contracts import ATOMS, SYSTEM, keys, require, validate_task, validate_world

def closure(world):
    known = set(world['facts'])
    while True:
        after = known | {r['then'] for r in world['rules'] if set(r['if']) <= known}
        if after == known:
            return known
        known = after

def make_dataset(seed=17, count=1024):
    require(type(seed) is int and type(count) is int and 1 <= count <= 1024, 'dataset_config')
    rng = random.Random(seed)
    worlds, seen = [], set()
    attempts = 0
    while len(worlds) < count:
        attempts += 1
        require(attempts <= 200000, 'generation_limit')
        facts = sorted(rng.sample(ATOMS, rng.choice([1, 1, 2])))
        rules = set()
        for _ in range(rng.randint(8, 16)):
            head = rng.choice(ATOMS)
            premises = tuple(sorted(rng.sample([a for a in ATOMS if a != head], rng.choice([1, 2]))))
            rules.add((premises, head))
        world = {'system': SYSTEM, 'facts': facts,
                 'rules': [{'id': f'r{i}', 'if': list(ps), 'then': head}
                           for i, (ps, head) in enumerate(sorted(rules))]}
        reached = closure(world)
        positive = sorted(reached - set(facts))
        negative = sorted(set(ATOMS) - reached)
        if not positive or not negative:
            continue
        ident = world_id(world)
        if ident in seen:
            continue
        seen.add(ident)
        targets = [rng.choice(positive), rng.choice(negative)]
        rng.shuffle(targets)
        worlds.append({'world_id': ident, 'world': world, 'targets': targets})
    rng.shuffle(worlds)
    train = 640 if count == 1024 else count * 5 // 8
    validation = 128 if count == 1024 else count // 8
    for i, row in enumerate(worlds):
        row['split'] = 'train' if i < train else ('validation' if i < train + validation else 'test')
    return {'schema': 'horn-dataset-v1', 'seed': seed, 'attempts': attempts, 'worlds': worlds}

def tasks(dataset, split=None):
    for row in dataset['worlds']:
        if split is not None and row['split'] != split:
            continue
        for target in row['targets']:
            yield {'id': row['world_id'] + ':' + target, 'world_id': row['world_id'],
                   'split': row['split'], 'world': row['world'], 'target': target}

def validate_dataset(dataset):
    keys(dataset, ['schema', 'seed', 'attempts', 'worlds'])
    require(dataset['schema'] == 'horn-dataset-v1', 'dataset_schema')
    require(type(dataset['worlds']) is list and 1 <= len(dataset['worlds']) <= 1024, 'dataset_size')
    require(type(dataset['seed']) is int and type(dataset['attempts']) is int and dataset['attempts'] >= len(dataset['worlds']), 'dataset_metadata')
    seen = set()
    for row in dataset['worlds']:
        keys(row, ['world_id', 'world', 'targets', 'split'])
        validate_world(row['world'])
        ident = world_id(row['world'])
        require(row['world_id'] == ident and ident not in seen, 'world_identity_or_duplicate')
        seen.add(ident)
        require(type(row['targets']) is list and len(row['targets']) == 2, 'targets')
        require(all(type(t) is str and t in ATOMS for t in row['targets']) and len(set(row['targets'])) == 2, 'targets')
    for task in tasks(dataset):
        validate_task(task)
    return dataset
