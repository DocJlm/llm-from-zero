"""Original integer cache ledger and tiny uint16 storage probe, not model inference."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import platform
import re
import struct


def load(path):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError('duplicate JSON key: ' + key)
            result[key] = value
        return result
    def reject(value):
        raise ValueError('non-finite JSON constant: ' + value)
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs, parse_constant=reject)
    if not isinstance(data, dict) or set(data) != {'schema', 'comparison_tokens', 'releases', 'toy', 'budget_cases'} or data['schema'] != 'authored-chatglm-cache-ledger-v1':
        raise ValueError('invalid schema or keys')
    integer(data['comparison_tokens'], 1, 2**24, 'comparison_tokens')
    if not isinstance(data['releases'], list) or not 1 <= len(data['releases']) <= 32:
        raise ValueError('releases must be a bounded list')
    ids = set()
    for row in data['releases']:
        if not isinstance(row, dict) or set(row) != {'id', 'source', 'layers', 'query_heads', 'kv_heads', 'head_dim', 'sequence_length', 'declared_dtype', 'bytes_per_element', 'tokenizer_max_length_text', 'tokenizer_config_sha256', 'scope'}:
            raise ValueError('invalid release keys')
        if not isinstance(row['id'], str) or not re.fullmatch(r'[a-z0-9-]{1,80}', row['id']) or row['id'] in ids:
            raise ValueError('invalid or duplicate release id')
        ids.add(row['id'])
        for name, high in [('layers', 256), ('query_heads', 256), ('kv_heads', 256), ('head_dim', 1024), ('sequence_length', 2**24)]:
            integer(row[name], 1, high, name)
        if row['query_heads'] % row['kv_heads'] or row['kv_heads'] > row['query_heads']:
            raise ValueError('KV groups must divide query heads')
        if type(row['bytes_per_element']) is not int or row['bytes_per_element'] != 2 or row['declared_dtype'] not in ['float16', 'bfloat16']:
            raise ValueError('this case uses a declared two-byte dtype')
        if data['comparison_tokens'] > row['sequence_length']:
            raise ValueError('comparison token count exceeds a declared sequence length')
        limit = row['tokenizer_max_length_text']
        if limit is not None and (not isinstance(limit, str) or not re.fullmatch(r'[1-9][0-9]{0,31}', limit)):
            raise ValueError('invalid tokenizer length declaration')
        source = row['source']
        if not isinstance(source, dict) or set(source) != {'repository', 'revision', 'config_url', 'config_sha256'}:
            raise ValueError('invalid source identity fields')
        for name, digits in [('revision', 40), ('config_sha256', 64)]:
            if not isinstance(source[name], str) or not re.fullmatch('[0-9a-f]{'+str(digits)+'}', source[name]):
                raise ValueError('invalid source digest')
        if not isinstance(source['repository'], str) or not isinstance(source['config_url'], str):
            raise ValueError('source identifiers must be strings')
        digest = row['tokenizer_config_sha256']
        if (limit is None) != (digest is None) or (digest is not None and (not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest))):
            raise ValueError('tokenizer limit must have a corresponding source identity')
        if not isinstance(row['scope'], str):
            raise ValueError('scope must be a string')
    toy = data['toy']
    if not isinstance(toy, dict) or set(toy) != {'layers', 'batch', 'query_heads', 'head_dim', 'base_tokens', 'long_tokens', 'base_kv_heads', 'long_kv_heads'}:
        raise ValueError('invalid toy keys')
    for name, high in [('layers', 4), ('batch', 2), ('query_heads', 16), ('head_dim', 8), ('base_tokens', 64), ('long_tokens', 64), ('base_kv_heads', 16), ('long_kv_heads', 16)]:
        integer(toy[name], 1, high, 'toy.'+name)
    if any(toy['query_heads'] % toy[k] or toy[k] > toy['query_heads'] for k in ['base_kv_heads', 'long_kv_heads']):
        raise ValueError('toy KV groups must divide query heads')
    if not isinstance(data['budget_cases'], list) or len(data['budget_cases']) > 32:
        raise ValueError('invalid budget cases')
    seen = set()
    for row in data['budget_cases']:
        if not isinstance(row, dict) or set(row) != {'id', 'release', 'prompt_tokens', 'reserved_new_tokens'} or not isinstance(row['id'], str) or not re.fullmatch(r'[a-z0-9-]{1,80}', row['id']) or row['id'] in seen or not isinstance(row['release'], str) or row['release'] not in ids:
            raise ValueError('invalid budget case identity')
        seen.add(row['id'])
        for name in ['prompt_tokens', 'reserved_new_tokens']:
            integer(row[name], 0, 2**24, name)
    return data


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('expected bounded integer for ' + label)


def payload(layers, batch, tokens, groups, dimension, size=2):
    return 2 * layers * batch * tokens * groups * dimension * size


def canonical_sha(values):
    return hashlib.sha256(struct.pack('<' + 'H' * len(values), *values)).hexdigest()


def toy_probe(toy, tokens, groups):
    layers, batch, heads, dim = (toy[k] for k in ['layers', 'batch', 'query_heads', 'head_dim'])
    count = layers * batch * tokens * groups * dim
    k = array('H', (i % 65536 for i in range(count)))
    v = array('H', ((7*i+3) % 65536 for i in range(count)))
    if k.itemsize != 2:
        raise RuntimeError('this probe requires a two-byte unsigned-short storage type')
    mapping = [h // (heads // groups) for h in range(heads)]
    repeated_k, repeated_v = array('H'), array('H')
    for layer in range(layers):
        for b in range(batch):
            for t in range(tokens):
                for h in range(heads):
                    start = ((((layer * batch + b) * tokens + t) * groups + mapping[h]) * dim)
                    repeated_k.extend(k[start:start+dim]); repeated_v.extend(v[start:start+dim])
    source_bytes = memoryview(k).nbytes + memoryview(v).nbytes
    repeated_bytes = memoryview(repeated_k).nbytes + memoryview(repeated_v).nbytes
    if source_bytes != payload(layers, batch, tokens, groups, dim) or repeated_bytes != payload(layers, batch, tokens, heads, dim):
        raise RuntimeError('buffer payload mismatch')
    return {'tokens': tokens, 'kv_groups': groups, 'query_to_kv_group': mapping, 'compact_buffer_bytes': source_bytes,
            'materialized_query_head_buffer_bytes': repeated_bytes, 'expansion_factor': heads // groups,
            'compact_k_sha256': canonical_sha(k), 'expanded_k_sha256': canonical_sha(repeated_k),
            'compact_v_sha256': canonical_sha(v), 'expanded_v_sha256': canonical_sha(repeated_v), 'hash_encoding': 'little-endian uint16',
            'scope': 'actual tiny uint16 placeholder buffers, no floating attention or process/GPU memory measurement'}


def inspect(case):
    rows = []
    for row in case['releases']:
        def count(tokens, groups):
            return payload(row['layers'], 1, tokens, groups, row['head_dim'], row['bytes_per_element'])
        full = count(row['sequence_length'], row['kv_heads'])
        rows.append({'id': row['id'], 'layers': row['layers'], 'query_heads': row['query_heads'], 'kv_heads': row['kv_heads'],
                     'sequence_length': row['sequence_length'], 'full_declared_window_KV_bytes': full, 'full_declared_window_KV_GiB': full / 2**30,
                     'at_comparison_tokens_KV_bytes': count(case['comparison_tokens'], row['kv_heads']),
                     'hypothetical_per_query_head_KV_bytes_at_comparison': count(case['comparison_tokens'], row['query_heads']),
                     'element_reduction_factor': row['query_heads'] // row['kv_heads'], 'tokenizer_max_length_text': row['tokenizer_max_length_text']})
    byid = {row['id']: row for row in case['releases']}; budgets = []
    for row in case['budget_cases']:
        release = byid[row['release']];total = row['prompt_tokens'] + row['reserved_new_tokens'];limit = release['tokenizer_max_length_text']
        combined = min(release['sequence_length'], int(limit)) if limit is not None else None
        budgets.append({**row, 'total_tokens': total, 'model_declared_limit': release['sequence_length'], 'fits_model_declaration': total <= release['sequence_length'],
                        'combined_declared_guard_limit': combined, 'fits_combined_declared_guard': total <= combined if combined is not None else None,
                        'note': 'authored already-counted token budget; no text tokenization, automatic truncation or backend support test'})
    toy = case['toy'];probes = [toy_probe(toy, toy[t], toy[g]) for t,g in [('base_tokens', 'base_kv_heads'), ('long_tokens', 'long_kv_heads')]]
    return {'scope': 'declared release KV element ledger and small original storage probe, not measured model inference memory',
            'environment': {'python': platform.python_version(), 'probe_storage': 'uint16', 'dependencies': 'standard library only'},
            'comparison_tokens': case['comparison_tokens'], 'release_ledgers': rows, 'budget_cases': budgets, 'toy_probes': probes,
            'toy_compact_ratio': probes[1]['compact_buffer_bytes'] / probes[0]['compact_buffer_bytes'],
            'operations': {'small_arrays_allocated': 8, 'model_weights_loaded': 0, 'tokenizers_executed': 0, 'model_forwards': 0, 'gpu_runs': 0}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=Path, default=Path(__file__).with_name('case-v1.json'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('output directory already exists')
    if args.case.name.casefold() in {'report.json', Path(__file__).name.casefold()}:
        parser.error('case filename collides with a saved artifact')
    try:
        case = load(args.case)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    report = inspect(case)
    report['sources'] = [{'name': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [args.case, Path(__file__)]]
    args.out.mkdir(parents=True, exist_ok=False)
    for p in [args.case, Path(__file__)]:
        (args.out / p.name).write_bytes(p.read_bytes())
    (args.out / 'report.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
    print(json.dumps({'completed': True, 'releases': len(report['release_ledgers']), **report['operations']}))


if __name__ == '__main__':
    main()
