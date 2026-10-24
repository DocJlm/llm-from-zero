"""Independent file scoring. No model, renderer, training or sampling imports."""
from pathlib import Path
import argparse, collections, json, math, pickle, sys
import numpy as np
import torch
from protocol import canonical, digest, file_sha, safe_path, write_json
from runtime_data import Data, require, integer
from read_audit import Audit
from scoring import invalid, read_prediction, score_clip
import checkpoint as ck

def tensor_identity(value):
    description = {'dtype': str(value.dtype), 'shape': list(value.shape),
                   'sha256': digest(value.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())}
    return digest(canonical(description))

def load_record(root, record, row, arm, condition, seed, source):
    expected = {'id', 'prediction', 'raw_file', 'raw_file_sha256', 'raw_sha256', 'clip_fraction_future', 'noise_seed'}
    require(type(record) is dict and set(record) == expected and record['id'] == row['id'], 'prediction envelope fields')
    require(record['raw_file'] == 'raw/'+row['id']+'.pt', 'fixed raw path')
    path = safe_path(root, record['raw_file'])
    require(file_sha(path) == record['raw_file_sha256'], 'raw container digest')
    try:
        raw_record = torch.load(path, map_location='cpu', weights_only=True)
    except (pickle.UnpicklingError, EOFError, IndexError, RuntimeError, ValueError, TypeError, OSError) as exc:
        raise ValueError('invalid raw tensor container: '+type(exc).__name__) from exc
    require(type(raw_record) is dict and set(raw_record) == {'kind', 'id', 'pixels', 'raw_sha256', 'payload_sha256'}, 'raw fields')
    require(raw_record['kind'] == 'boat152-raw-v1' and raw_record['id'] == row['id'], 'raw request identity')
    require(ck.identity({k: v for k, v in raw_record.items() if k != 'payload_sha256'}) == raw_record['payload_sha256'], 'raw payload digest')
    raw = raw_record['pixels']
    require(isinstance(raw, torch.Tensor) and raw.dtype == torch.float32 and raw.shape == (1, 3, 13, 32, 32) and bool(torch.isfinite(raw).all()), 'finite full-shape raw video')
    require(tensor_identity(raw) == record['raw_sha256'] == raw_record['raw_sha256'], 'raw numerical identity')
    derived = int(digest(canonical({'version': 'boat152-sample-v1', 'seed': seed, 'id': row['id']}))[:16], 16) % (2**63-1)
    require(type(record['noise_seed']) is int and record['noise_seed'] == derived, 'noise seed binding')
    expected_noise = torch.randn((1, 3, 13, 32, 32), generator=torch.Generator().manual_seed(derived), dtype=torch.float32)
    require(torch.equal(raw[:, :, 0], expected_noise[:, :, 0]), 'first noise placeholder changed')
    images = read_prediction(root, record['prediction'], row, arm, condition)
    # Independently use Torch round/clamp, instead of the generator's NumPy converter.
    future = torch.round((raw[0, :, 1:].clamp(-1, 1)+1)*127.5).to(torch.uint8).permute(1, 2, 3, 0).numpy()
    require(np.array_equal(images[0], source) and np.array_equal(images[1:], future), 'independent raw-to-PNG conversion')
    fraction = int((raw[:, :, 1:].abs() > 1).sum()) / raw[:, :, 1:].numel()
    require(type(record['clip_fraction_future']) is float and math.isfinite(record['clip_fraction_future']) and
            abs(record['clip_fraction_future']-fraction) < 1e-12, 'future clipping fraction')
    return images, fraction

def evaluate(data, root, arm, condition, selection, seed):
    require(data.role == 'score' and arm in ['text', 'replace', 'concat'] and condition in ['correct', 'mirror'], 'scoring role/configuration')
    require(integer(seed, 0, 2**31-1), 'scoring seed')
    root = Path(root).resolve()
    expected = data.selected(selection)
    ids = [r['id'] for r in expected]
    truths = data.truths()
    output_audit = Audit(root)
    allowed = [root/'predictions.jsonl', root/'run-manifest.json']
    for rid in ids:
        allowed.append(root/'raw'/f'{rid}.pt')
        allowed.extend(root/'clips'/rid/f'frame-{f:03d}.png' for f in range(13))
    groups = collections.defaultdict(list)
    malformed, unknown = [], []
    manifest_error = None
    producer = None
    rows = []
    with output_audit.scope('score-output', allowed, ids):
        path = root/'predictions.jsonl'
        for n, line in enumerate(path.read_bytes().splitlines() if path.exists() else [], 1):
            try:
                record = json.loads(line)
                require(type(record) is dict and type(record.get('id')) is str, 'record id')
                if record['id'] in ids:
                    groups[record['id']].append(record)
                else:
                    unknown.append(record['id'])
            except (ValueError, TypeError, KeyError) as exc:
                malformed.append({'line': n, 'error': str(exc)})
        try:
            producer = json.loads((root/'run-manifest.json').read_bytes())
            require(type(producer) is dict and set(producer) == {'schema', 'dataset_sha256', 'settings', 'arm', 'expected', 'teacher_payload_sha256', 'model_sha256', 'complete', 'total_steps'}, 'producer fields')
            require(producer['schema'] == 'turning-boat-predictions-v1' and producer['dataset_sha256'] == data.identity and
                    producer['arm'] == arm and producer['expected'] == expected, 'producer scope/data/arm')
            s = producer['settings']
            require(type(s) is dict and set(s) == {'seed', 'condition', 'selection', 'threads', 'steps', 'sampler', 'shift', 'guidance'}, 'producer settings')
            require(s['seed'] == seed and s['condition'] == condition and s['selection'] == selection and
                    s['steps'] == (8 if selection == 'diagnostic' else 16) and s['sampler'] == 'Euler' and
                    s['shift'] == s['guidance'] == 1. and integer(s['threads'], 1, 32), 'producer settings differ from caller')
            require(type(producer['complete']) is bool and integer(producer['total_steps'], 0, len(ids)*s['steps']) and
                    producer['complete'] == (producer['total_steps'] == len(ids)*s['steps']), 'producer completion boundary')
            require(all(type(producer[k]) is str and len(producer[k]) == 64 and all(c in '0123456789abcdef' for c in producer[k])
                        for k in ['model_sha256', 'teacher_payload_sha256']), 'producer checkpoint identities')
        except (ValueError, TypeError, KeyError, OSError) as exc:
            manifest_error = type(exc).__name__+': '+str(exc)
        for row in expected:
            rid = row['id']
            metric, error, fraction = invalid('not scored'), None, None
            try:
                require(manifest_error is None, 'invalid producer manifest: '+str(manifest_error))
                require(len(groups[rid]) == 1, 'missing prediction' if not groups[rid] else 'duplicate predictions')
                source = data.source(row)
                frames, fraction = load_record(root, groups[rid][0], row, arm, condition, seed, source)
                metric = score_clip(frames, truths[rid], source, data.background(row), data.target(row))
            except (ValueError, RuntimeError, KeyError, TypeError, OSError, EOFError, pickle.UnpicklingError) as exc:
                error = type(exc).__name__+': '+str(exc)
                metric = invalid(error)
            rows.append({'id': rid, 'world_id': truths[rid]['world_id'], 'metrics': metric,
                         'clip_fraction_future': fraction, 'error': error})
    fields = ['protocol_valid', 'first_source_exact', 'appearance_all', 'background_all', 'turn_order', 'path_exact', 'strict_success']
    counts = {k: sum(bool(r['metrics'][k]) for r in rows) for k in fields}
    continuous = {}
    for key in ['future_rgb_mae', 'location_mae_valid_only', 'background_max_error_valid_only']:
        values = [r['metrics'][key] for r in rows if r['metrics'][key] is not None]
        continuous[key] = {'value': float(np.mean(values)) if values else None, 'valid_clips': len(values)}
    worlds = collections.defaultdict(list)
    for row in rows:
        worlds[row['world_id']].append(int(row['metrics']['strict_success']))
    keys = list(worlds)
    rng = np.random.default_rng(15203)
    bootstrap = []
    for _ in range(1000):
        selected = rng.integers(0, len(keys), size=len(keys))
        success = sum(sum(worlds[keys[i]]) for i in selected)
        total = sum(len(worlds[keys[i]]) for i in selected)
        bootstrap.append(success/total)
    result = {'schema': 'turning-boat-score-v1', 'arm': arm, 'condition': condition, 'selection': selection,
              'seed': seed, 'dataset_sha256': data.identity, 'expected_requests': len(ids), 'expected_ids': ids,
              'counts': counts, 'rates': {k: v/len(ids) for k, v in counts.items()},
              'continuous_valid_only': continuous,
              'valid_localized_future_frames': sum(r['metrics']['valid_localized_future_frames'] for r in rows),
              'future_frame_denominator': len(ids)*12,
              'worlds': len(keys), 'strict_cluster_bootstrap': {'unit': 'world', 'replicates': 1000, 'seed': 15203,
                                                            'interval': np.quantile(bootstrap, [.025, .975]).tolist()},
              'protocol': {'missing': sum(not groups[i] for i in ids), 'duplicate_ids': sum(len(groups[i]) > 1 for i in ids),
                           'malformed_lines': malformed, 'unknown_ids': unknown, 'producer_manifest_error': manifest_error,
                           'producer_complete': producer.get('complete') if type(producer) is dict else None},
              'rows': rows, 'neural_calls': 0, 'model_module_in_process': 'model' in sys.modules,
              'renderer_module_in_process': 'scene' in sys.modules, 'diagnostic_only': selection == 'diagnostic'}
    return result, output_audit.events

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--predictions', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--arm', choices=['text', 'replace', 'concat'], required=True)
    parser.add_argument('--condition', choices=['correct', 'mirror'], default='correct')
    parser.add_argument('--selection', choices=['full', 'diagnostic'], default='full')
    parser.add_argument('--seed', type=int, default=152)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    data = Data(args.data, 'score')
    result, output_reads = evaluate(data, args.predictions, args.arm, args.condition, args.selection, args.seed)
    result['source_sha256'] = ck.source_identity('evaluation152-v1')
    write_json(args.out/'result.json', result)
    write_json(args.out/'read-audit.json', {'data': data.audit.events, 'outputs': output_reads})
    print({k: result[k] for k in ['arm', 'condition', 'expected_requests', 'counts', 'model_module_in_process', 'renderer_module_in_process']})

if __name__ == '__main__':
    main()
