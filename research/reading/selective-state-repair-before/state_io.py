"""Numerical checkpoint identity. JSON does not preserve autograd graphs."""
import hashlib
import json
import math
from pathlib import Path
import torch
from mechanisms import Cache, CORE_VERSION, parameter_fingerprint, input_fingerprint, tensors

HERE = Path(__file__).resolve().parent


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def identity(f):
    inputs = {k: f[k] for k in ('X', 'a', 'B', 'C', 'doc', 'valid', 'initial_state', 'initial_doc')}
    return {
        'schema': 1, 'core_version': CORE_VERSION, 'fixture_sha256': digest(f),
        'input_sha256': digest(inputs), 'parameter_sha256': digest(f['parameters']),
        'dtype': f['dtype'], 'shape': f['shape'],
        'source_sha256': {name: hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                          for name in ('mechanisms.py', 'state_io.py')},
    }


def metadata_at(f, cursor):
    if type(cursor) is not int or not 0 <= cursor <= f['shape']['time']:
        raise ValueError('cursor outside input')
    docs, seen, counts = list(f['initial_doc']), [[d] for d in f['initial_doc']], [0]*len(f['initial_doc'])
    for b in range(len(docs)):
        for t in range(cursor):
            if not f['valid'][b][t]:
                continue
            d = f['doc'][b][t]
            if d != docs[b]:
                if d in seen[b]:
                    raise ValueError('invalid document sequence')
                seen[b].append(d)
                docs[b], counts[b] = d, 0
            counts[b] += 1
    return {'current_doc': docs, 'seen_docs': seen, 'counts': counts, 'cursor': cursor}


def make_payload(cache, f):
    v = tensors(f)
    s = f['shape']
    if (cache.values.dtype != torch.float64 or cache.values.device.type != 'cpu'
        or tuple(cache.values.shape) != (s['batch'],s['heads'],s['value'],s['state'])
        or not torch.isfinite(cache.values).all()):
        raise ValueError('cache does not satisfy the declared numerical state contract')
    data_fp = input_fingerprint(v['X'],v['a'],v['B'],v['C'],v['initial_state'],f['doc'],f['valid'],f['initial_doc'])
    if cache.parameter_fingerprint != parameter_fingerprint(v['write_gain']) or cache.input_fingerprint != data_fp:
        raise ValueError('cannot relabel an old state with new parameter/input identity')
    meta = {'current_doc': cache.current_doc, 'seen_docs': cache.seen_docs,
            'counts': cache.counts, 'cursor': cache.cursor}
    if meta != metadata_at(f, cache.cursor):
        raise ValueError('cache metadata does not match prefix')
    payload = {'identity': identity(f), 'metadata': meta, 'state': cache.values.detach().tolist(),
               'autograd_graph_preserved': False}
    payload['payload_sha256'] = digest(payload)
    return payload


def save_cache(path, cache, f):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(make_payload(cache, f), handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def load_payload(payload, f, require_graph=False):
    if require_graph:
        raise ValueError('JSON cannot restore a prefix autograd graph')
    if set(payload) != {'identity', 'metadata', 'state', 'autograd_graph_preserved', 'payload_sha256'}:
        raise ValueError('checkpoint fields mismatch')
    body = {k: v for k, v in payload.items() if k != 'payload_sha256'}
    if digest(body) != payload['payload_sha256']:
        raise ValueError('checkpoint payload digest mismatch')
    if payload['identity'] != identity(f) or payload['autograd_graph_preserved'] is not False:
        raise ValueError('checkpoint input/parameter/source identity mismatch')
    meta = payload['metadata']
    if set(meta) != {'current_doc', 'seen_docs', 'counts', 'cursor'} or meta != metadata_at(f, meta['cursor']):
        raise ValueError('checkpoint metadata mismatch')
    if (any(type(x) is not int for x in meta['current_doc']+meta['counts'])
        or any(type(x) is not int for row in meta['seen_docs'] for x in row)):
        raise ValueError('checkpoint metadata requires integers, not bool/coercible values')
    state = torch.tensor(payload['state'], dtype=torch.float64)
    s = f['shape']
    expected = (s['batch'], s['heads'], s['value'], s['state'])
    if tuple(state.shape) != expected or not torch.isfinite(state).all():
        raise ValueError('checkpoint state shape/finiteness mismatch')
    gain = torch.tensor(f['parameters']['write_gain'], dtype=torch.float64)
    v = tensors(f)
    data_fp = input_fingerprint(v['X'],v['a'],v['B'],v['C'],v['initial_state'],f['doc'],f['valid'],f['initial_doc'])
    return Cache(state, list(meta['current_doc']), [list(v) for v in meta['seen_docs']],
                 list(meta['counts']), meta['cursor'], parameter_fingerprint(gain), data_fp)


def load_cache(path, f, require_graph=False):
    with Path(path).open(encoding='utf-8') as handle:
        return load_payload(json.load(handle), f, require_graph)
