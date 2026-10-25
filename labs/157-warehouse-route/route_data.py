"""Deterministic original data; truth stays separate from public inputs."""
import random
from collections import Counter
from pathlib import Path
from finite_routes import family_key, shortest_route
from route_io import VERSION, SYMBOLS, content_hash, digest, write_json, write_jsonl

SIZES = {'train': 2048, 'validation': 256, 'test': 256, 'length_ood': 128, 'structure_ood': 128}
DIAGNOSTIC = {'train': 16, 'validation': 8, 'test': 8, 'length_ood': 4, 'structure_ood': 4}


def generate(out, seed=17):
    out = Path(out)
    if out.exists():
        raise ValueError('output must not exist')
    rng, seen, results, stats = random.Random(seed), set(), {}, {}
    # Split assignment precedes label permutations. One canonical family per row.
    for split, count in SIZES.items():
        accepted, attempts, rejected = [], 0, Counter()
        while len(accepted) < count:
            attempts += 1
            if attempts > 500000:
                raise RuntimeError(f'{split}: insufficient unique families, accepted={len(accepted)}')
            n = rng.choice([9, 10] if split == 'structure_ood' else [6, 7, 8])
            nodes = list(SYMBOLS[:n])
            roles = rng.sample(nodes, 4)
            density = rng.choice([.13, .18, .23, .28]) if split == 'length_ood' else rng.choice([.2, .3, .4])
            edges = [[a, b] for a in nodes for b in nodes if a != b and rng.random() < density]
            task = {'version': VERSION, 'id': 'candidate', 'nodes': nodes, 'edges': edges,
                    'start': roles[0], 'goal': roles[1], 'waypoints': roles[2:], 'max_actions': 64}
            answer = shortest_route(task)
            low, high = (12, 18) if split == 'length_ood' else ((4, 12) if split == 'structure_ood' else (4, 8))
            if answer is None or not low <= len(answer) <= high:
                rejected['unreachable_or_length'] += 1
                continue
            key = family_key(task)
            if key in seen:
                rejected['isomorphic_family'] += 1
                continue
            seen.add(key)
            # Renaming is independent of roles and selected split. All symbol values
            # are protocol declarations, not inferred from validation/test content.
            labels = rng.sample(list(SYMBOLS), n)
            mapping = dict(zip(nodes, labels))
            task['nodes'] = sorted(labels)
            task['edges'] = sorted([[mapping[a], mapping[b]] for a, b in edges])
            task['start'], task['goal'] = mapping[roles[0]], mapping[roles[1]]
            task['waypoints'] = [mapping[x] for x in roles[2:]]
            task['max_actions'] = len(answer) + rng.randrange(4)
            task['id'] = f'{split}-{len(accepted):04d}'
            answer = shortest_route(task)
            truth = {'id': task['id'], 'input_hash': content_hash(task), 'family_hash': key,
                     'shortest_actions': len(answer), 'reference_actions': answer}
            accepted.append((task, truth))
        results[split] = accepted
        stats[split] = {'count': count, 'attempts': attempts, 'rejected': dict(rejected),
                        'nodes': dict(Counter(len(t['nodes']) for t, _ in accepted)),
                        'shortest_actions': dict(Counter(x['shortest_actions'] for _, x in accepted)),
                        'budgets': dict(Counter(t['max_actions'] for t, _ in accepted))}
    # No partial dataset is written until every requested group is available.
    for split, pairs in results.items():
        write_jsonl(out / 'full' / split / 'inputs.jsonl', [t for t, _ in pairs])
        write_jsonl(out / 'full' / split / 'truth.jsonl', [x for _, x in pairs])
        selected = [(t, x) for t, x in pairs if t['max_actions'] <= 12][:DIAGNOSTIC[split]]
        if len(selected) != DIAGNOSTIC[split]:
            raise RuntimeError(f'diagnostic candidates insufficient for {split}')
        write_jsonl(out / 'diagnostic' / split / 'inputs.jsonl', [t for t, _ in selected])
        write_jsonl(out / 'diagnostic' / split / 'truth.jsonl', [x for _, x in selected])
    write_json(out / 'manifest.json', {'version': VERSION, 'seed': seed, 'counts': SIZES,
               'diagnostic_counts': DIAGNOSTIC, 'unique_full_families': len(seen), 'statistics': stats,
               'diagnostic_relation': 'byte-identical rows selected from their own full split, max_actions<=12',
               'split_rule': 'role-colored exact graph isomorphism; budget and labels excluded',
               'files': [{'path': p.relative_to(out).as_posix(), 'sha256': __import__('hashlib').sha256(p.read_bytes()).hexdigest()}
                         for p in sorted(out.rglob('*.jsonl'))]})
    return stats
