"""CPU arithmetic only. All scores/text in examples-v1.json are authored fixtures."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path


def load(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key: ' + key)
            result[key] = value
        return result

    def invalid(value):
        raise ValueError('non-finite JSON number: ' + value)

    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=invalid)


def positive_int(value):
    if type(value) is not int or value <= 0:
        raise ValueError('expected positive integer')
    return value


def scalar(value):
    if isinstance(value, bool):
        raise ValueError('boolean is not a score/probability')
    return Fraction(str(value))


def ratio(value):
    return {'exact': str(value), 'decimal': float(value)}


def model_counts(row):
    d, n, v, t, h = [positive_int(row[key]) for key in
                     ['hidden_size', 'layers', 'vocabulary', 'position_slots', 'heads']]
    if d % h or len(row['attention_layers']) != n:
        raise ValueError('inconsistent attention dimensions')
    if any(kind not in ('global', 'local') for kind in row['attention_layers']):
        raise ValueError('unknown attention type')
    parts = {'token_embedding': v*d, 'position_embedding': t*d,
             'attention_matrices': n*4*d*d, 'mlp_matrices': n*8*d*d,
             'attention_output_bias': n*d, 'mlp_bias': n*5*d,
             'block_layer_norm': n*4*d, 'final_layer_norm': 2*d}
    total = sum(parts.values())
    return {'repository': row['repository'], 'revision': row['revision'],
            'parts': parts, 'total_unique_parameters': total, 'head_dim': d//h,
            'fp32_parameter_payload_bytes': 4*total,
            'configured_bool_attention_mask_bytes': n*t*t,
            'scope': 'default tied GPT-Neo construction arithmetic, not loaded tensors or runtime peak'}


def overlap(candidate, reference, n):
    positive_int(n)
    def grams(text):
        words = text.split()
        return [tuple(words[i:i+n]) for i in range(len(words)-n+1)]
    c, r = grams(candidate), grams(reference)
    if not c:
        return {'candidate_ngram_positions': 0, 'membership_precision': None,
                'clipped_precision': None, 'reason': 'no candidate ngram denominator'}
    membership = sum(g in set(r) for g in c)
    clipped = sum((Counter(c) & Counter(r)).values())
    return {'candidate_ngram_positions': len(c), 'membership_matches': membership,
            'clipped_matches': clipped, 'membership_precision': ratio(Fraction(membership, len(c))),
            'clipped_precision': ratio(Fraction(clipped, len(c))),
            'scope': 'explicit authored definitions, not a claim about the original paper implementation'}


def normalize(value, low, high):
    value, low, high = map(scalar, (value, low, high))
    if high < low:
        raise ValueError('maximum is below minimum')
    if high == low:
        return None
    return ratio((value-low)/(high-low))


def greedy_example(case):
    first = {key: scalar(value) for key, value in case['first'].items()}
    second = {key: {k: scalar(v) for k, v in row.items()} for key, row in case['second'].items()}
    if set(first) != set(second):
        raise ValueError('missing conditional row')
    for distribution in [first, *second.values()]:
        if not distribution or sum(distribution.values()) != 1 or any(p < 0 for p in distribution.values()):
            raise ValueError('invalid probability distribution')
    best = lambda dist: min(dist, key=lambda key: (-dist[key], key))
    a = best(first)
    b = best(second[a])
    paths = {(x, y): p*q for x, p in first.items() for y, q in second[x].items()}
    joint = best(paths)
    return {'greedy_path': [a, b], 'greedy_probability': ratio(paths[a, b]),
            'joint_best_path': list(joint), 'joint_best_probability': ratio(paths[joint]),
            'all_paths': [{'path': list(k), 'probability': ratio(v)} for k, v in sorted(paths.items())],
            'source': 'authored two-step probability tree, not model inference'}


def score_groups(groups):
    ids = [row['prompt_id'] for row in groups]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('no prompts or duplicate prompt IDs')
    total_expected = sum(len(row['scores']) for row in groups)
    by_prompt, all_present = [], []
    for row in groups:
        scores = [scalar(v) for v in row['scores'] if v is not None]
        all_present.extend(scores)
        by_prompt.append({'prompt_id': row['prompt_id'], 'expected': len(row['scores']),
                          'observed': len(scores),
                          'observed_mean': ratio(sum(scores)/len(scores)) if scores else None})
    prompt_means = [scalar(row['observed_mean']['exact']) for row in by_prompt if row['observed_mean']]
    return {'expected_outputs': total_expected, 'observed_outputs': len(all_present),
            'missing_outputs': total_expected-len(all_present), 'prompts': by_prompt,
            'observed_output_weighted_mean': ratio(sum(all_present)/len(all_present)) if all_present else None,
            'observed_prompt_weighted_mean': ratio(sum(prompt_means)/len(prompt_means)) if prompt_means else None,
            'warning': 'Observed-only means do not remove selection bias from missing scores; no confidence interval computed.'}


def audit(facts, examples):
    if facts['schema'] != 'tinystories-facts-v1' or examples['schema'] != 'tinystories-authored-examples-v1':
        raise ValueError('wrong input schema')
    expected_assumptions = {'mlp_multiplier': 4, 'tied_output_head': True, 'qkv_bias': False,
                           'attention_output_bias': True, 'mlp_bias': True, 'layer_norm_affine': True}
    for key, value in expected_assumptions.items():
        if type(facts['assumptions'][key]) is not type(value) or facts['assumptions'][key] != value:
            raise ValueError('unsupported construction assumption: '+key)
    rows = facts['models']
    if len({r['repository'] for r in rows}) != len(rows):
        raise ValueError('duplicate repository ID')
    groups = defaultdict(list)
    for row in rows:
        groups[row['declared_weight_file']['sha256']].append(row['repository'])
    norm = examples['normalization']
    over = examples['overlap']
    return {
        'scope': 'CPU arithmetic on factual metadata and authored examples; not model training, generation, human scoring or original paper reproduction',
        'models': [model_counts(row) for row in rows],
        'declared_unique_weight_hashes': len(groups),
        'declared_aliases': [{'sha256': h, 'repositories': repos} for h, repos in sorted(groups.items()) if len(repos)>1],
        'weight_bytes_locally_verified': False,
        'overlap': overlap(over['candidate'], over['reference'], over['n']),
        'normalization': {'old_endpoint': normalize(norm['score'], norm['minimum'], norm['old_maximum']),
                          'new_endpoint': normalize(norm['score'], norm['minimum'], norm['new_maximum'])},
        'greedy': greedy_example(examples['greedy']),
        'balanced_scores': score_groups(examples['grouped_scores']),
        'missing_scores': score_groups(examples['missingness_example']),
        'executed_model_forwards': 0, 'executed_training_updates': 0,
        'downloaded_weights': 0, 'paid_judge_calls': 0,
    }


def main():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--facts', type=Path, default=base/'facts-v1.json')
    parser.add_argument('--examples', type=Path, default=base/'examples-v1.json')
    parser.add_argument('--out', type=Path, required=True, help='new result directory; never overwrite')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('output directory already exists; choose a new directory')
    result = audit(load(args.facts), load(args.examples))
    result['inputs'] = [{ 'name': path.name, 'bytes': path.stat().st_size,
                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
                        for path in (args.facts, args.examples, Path(__file__))]
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'completed': True, 'models': len(result['models']),
                      'declared_weight_hashes': result['declared_unique_weight_hashes'],
                      'model_calls': 0}, ensure_ascii=False))


if __name__ == '__main__':
    main()
