"""Independently re-evaluate saved output; do not import the producing core."""
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import math
import sys

D = Path(__file__).resolve().parent


def same(actual, expected, path='root'):
    if type(expected) is float:
        assert type(actual) in (int, float) and math.isfinite(actual), path
        assert math.isclose(actual, expected, rel_tol=1e-11, abs_tol=1e-11), path
    elif type(expected) is dict:
        assert type(actual) is dict and set(actual) == set(expected), path
        for k in expected:
            same(actual[k], expected[k], path+'.'+k)
    elif type(expected) is list:
        assert type(actual) is list and len(actual) == len(expected), path
        for i, v in enumerate(expected):
            same(actual[i], v, path+f'[{i}]')
    else:
        assert type(actual) is type(expected) and actual == expected, path


def probability_oracle(row):
    arrays = {k: [Fraction(x) for x in row[k]] for k in ['prior', 'q', 'decoder_A']}
    assert all(len(v) == 2 and all(0 < x < 1 for x in v) for v in arrays.values())
    p, q, d = [arrays[k] for k in ['prior', 'q', 'decoder_A']]
    assert sum(p) == sum(q) == 1
    j0, j1 = p[0]*d[0], p[1]*d[1]
    total = j0+j1
    r = [j0/total, j1/total]
    # Separate reconstruction and prior KL, rather than a mean of log weights.
    reconstruction = sum(float(q[i])*math.log(float(d[i])) for i in range(2))
    regularizer = sum(float(q[i])*math.log(float(q[i]/p[i])) for i in range(2))
    kl = sum(float(q[i])*math.log(float(q[i]/r[i])) for i in range(2))
    elbo = reconstruction-regularizer
    assert math.isclose(math.log(float(total))-elbo, kl, abs_tol=1e-11)
    return {**{k: list(map(str, v)) for k, v in arrays.items()},
            'joint_A': [str(j0), str(j1)], 'marginal_A': str(total), 'posterior_A': list(map(str, r)),
            'log_probability': math.log(float(total)), 'elbo': elbo, 'posterior_kl': kl,
            'importance_weights': [str(j0/q[0]), str(j1/q[1])],
            'true_event_perplexity': 1/float(total), 'elbo_event_perplexity': math.exp(-elbo)}


def flow_oracle(c):
    assert set(c) == {'prefix', 'budget', 'block', 'patch', 'steps', 'eos_index', 'seed', 'sample_id'}
    for k, lo, hi in [('prefix', 0, 128), ('budget', 0, 128), ('block', 1, 16),
                      ('patch', 1, 4), ('steps', 1, 32), ('seed', 0, 2**63-1)]:
        assert type(c[k]) is int and lo <= c[k] <= hi
    p, n, b, patch, steps, eos = [c[k] for k in ['prefix', 'budget', 'block', 'patch', 'steps', 'eos_index']]
    assert p % patch == 0
    assert eos is None or type(eos) is int and 0 <= eos <= 255
    assert type(c['sample_id']) is str and 1 <= len(c['sample_id']) <= 128
    width, offset = b*patch, p % (b*patch)
    returned_count = min(n, eos+1) if eos is not None else n
    count = (offset+returned_count+width-1)//width if returned_count else 0
    tokens = lambda start, end: ['EOS' if i == eos else f'token-{i}' for i in range(start, end)]
    events, blocks = [], []
    if count and p:
        events.append({'kind': 'encode', 'tokens': p})
    initial_cache = p//width*b
    if count and initial_cache:
        events.append({'kind': 'prefill', 'latent_positions': initial_cache})
    for j in range(count):
        cache = initial_cache+j*b
        for s in range(steps):
            identity = ['cola-companion-v1', c['seed'], c['sample_id'], j*steps+s]
            key = hashlib.sha256(json.dumps(identity, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()
            events.extend({'kind': 'denoise', 'block_index': j, 'step': s, 'branch': branch,
                           'noise_key': key, 'cache_positions': cache}
                          for branch in ('conditioned', 'unconditioned'))
        events += [{'kind': 'commit', 'block_index': j, 'cache_before': cache, 'cache_after': cache+b},
                   {'kind': 'decode', 'block_index': j, 'token_capacity': width}]
        start, end = max(0, j*width-offset), (j+1)*width-offset
        pref = [f'prefix-{p-offset+i}' for i in range(offset)] if j == 0 else []
        blocks.append({'block_index': j, 'prefix_positions': offset if j == 0 else 0,
                       'raw_decoded': pref+tokens(start, end), 'accepted': tokens(start, min(end, returned_count)),
                       'cache_after': cache+b})
    return {'config': c, 'events': events, 'blocks': blocks, 'returned': tokens(0, returned_count),
            'reason': 'eos' if eos is not None and eos < n else 'budget',
            'counts': {'encode': int(count > 0 and p > 0), 'prefill': int(count > 0 and initial_cache > 0),
                       'denoise': count*steps*2, 'commit': count, 'decode': count},
            'scope': 'fixed symbolic tokens; no learned model, timing, or cache tensors'}


def mask_oracle(lengths, block):
    assert type(block) is int and 1 <= block <= 16
    assert type(lengths) is list and 1 <= len(lengths) <= 4
    assert all(type(n) is int and 1 <= n <= 12 for n in lengths)
    positions = [{'sample': s, 'position': i, 'copy': c} for c in ('clean', 'noisy')
                 for s in range(len(lengths)) for i in range(lengths[s])]
    visible = []
    for query in positions:
        s, pos, copy = [query[k] for k in ('sample', 'position', 'copy')]
        first = pos-pos % block
        clean_end = min(lengths[s], first+block) if copy == 'clean' else first
        keys = {(s, k, 'clean') for k in range(clean_end)}
        if copy == 'noisy':
            keys |= {(s, k, 'noisy') for k in range(first, min(first+block, lengths[s]))}
        visible.append([int((x['sample'], x['position'], x['copy']) in keys) for x in positions])
    return {'lengths': lengths, 'block': block, 'layout': 'clean|noisy',
            'positions': positions, 'allowed': visible}


def score_oracle(truth, prediction):
    gold = {}
    for line in truth.splitlines():
        x = json.loads(line)
        assert type(x) is dict and set(x) == {'task', 'id', 'answer'}
        assert all(type(x[k]) is str and len(x[k]) for k in ('task', 'id'))
        assert x['answer'] in ['A', 'B', 'C', 'D']
        key = (x['task'], x['id'])
        assert key not in gold
        gold[key] = x['answer']
    assert gold
    errors, groups, accepted = [], {k: [] for k in gold}, {}
    for number, line in enumerate(prediction.splitlines(), 1):
        try:
            x = json.loads(line)
        except ValueError:
            errors.append({'line': number, 'reason': 'invalid_json'})
            continue
        if not (type(x) is dict and set(x) == {'task', 'id', 'answer'} and
                all(type(x[k]) is str and x[k] for k in ('task', 'id'))):
            errors.append({'line': number, 'reason': 'schema'})
        elif (x['task'], x['id']) not in gold:
            errors.append({'line': number, 'reason': 'unknown_id'})
        else:
            groups[x['task'], x['id']].append((number, x['answer']))
    for key, rows in groups.items():
        if len(rows) > 1:
            errors += [{'line': i, 'reason': 'duplicate_id'} for i, _ in rows]
        elif rows:
            number, value = rows[0]
            if value in ['A', 'B', 'C', 'D']:
                accepted[key] = value
            else:
                errors.append({'line': number, 'reason': 'invalid_answer'})
    tasks = []
    for name in sorted({t for t, i in gold}):
        keys = {k for k in gold if k[0] == name}
        have = keys & accepted.keys()
        correct = len([k for k in have if accepted[k] == gold[k]])
        tasks.append({'task': name, 'expected': len(keys), 'valid': len(have), 'correct': correct,
                      'accuracy_full_denominator': correct/len(keys),
                      'accuracy_valid_only': correct/len(have) if have else None})
    correct = sum(x['correct'] for x in tasks)
    covered = [x['accuracy_valid_only'] for x in tasks if x['valid']]
    return {'tasks': tasks, 'expected': len(gold), 'valid': len(accepted), 'correct': correct,
            'coverage': len(accepted)/len(gold), 'micro_accuracy_full': correct/len(gold),
            'macro_accuracy_full': sum(x['accuracy_full_denominator'] for x in tasks)/len(tasks),
            'conditional_accuracy_valid': correct/len(accepted) if accepted else None,
            'macro_accuracy_covered_tasks': sum(covered)/len(covered) if covered else None,
            'complete': len(accepted) == len(gold) and not errors,
            'missing_or_invalid': [list(k) for k in sorted(set(gold)-accepted.keys())],
            'issues': sorted(errors, key=lambda x: (x['line'], x['reason']))}


def verify(folder):
    folder = Path(folder)
    manifest = json.loads((folder/'manifest.json').read_bytes())
    assert set(manifest) == {'schema', 'source', 'outputs'}
    assert manifest['schema'] == 'cola-companion-manifest-v1'
    source_names = {p.name for p in D.iterdir() if p.is_file()}
    output_names = {'report.json', 'truth.jsonl', 'predictions.jsonl', 'analytic.json', 'analytic.log'}
    assert {p.name for p in folder.iterdir()} == output_names | {'manifest.json'}
    for key, root, names in [('source', D, source_names), ('outputs', folder, output_names)]:
        assert len(manifest[key]) == len(names)
        assert {x['path'] for x in manifest[key]} == names
        for row in manifest[key]:
            assert set(row) == {'path', 'bytes', 'sha256'}
            raw = (root/row['path']).read_bytes()
            assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
    report = json.loads((folder/'report.json').read_bytes())
    assert set(report) == {'schema', 'scope', 'probability', 'trajectory', 'visibility', 'scoring'}
    assert report['schema'] == 'cola-companion-v1'
    assert report['scope'] == 'original exact/analytic and symbolic examples; zero neural calls'
    same(report['probability'], probability_oracle(report['probability']))
    same(report['trajectory'], flow_oracle(report['trajectory']['config']))
    same(report['visibility'], mask_oracle([3, 5], report['trajectory']['config']['block']))
    same(report['scoring'], score_oracle((folder/'truth.jsonl').read_text('utf-8'),
                                        (folder/'predictions.jsonl').read_text('utf-8')))
    expected = (D/'analytic-reference.sha256').read_text('utf-8').strip()
    assert hashlib.sha256((folder/'analytic.json').read_bytes()).hexdigest() == expected, 'analytic reference'
    return {'passed': True, 'source_files': len(source_names), 'output_files': len(output_names),
            'mask_cells': 256, 'flow_events': len(report['trajectory']['events']),
            'analytic_groups_reused': 11, 'neural_calls': 0}


if __name__ == '__main__':
    print(json.dumps(verify(sys.argv[1]), ensure_ascii=False))
