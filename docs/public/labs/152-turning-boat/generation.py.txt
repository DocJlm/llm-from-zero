"""Real model Euler generation with active-request and committed-file recovery."""
from pathlib import Path
import math, pickle
import numpy as np
from PIL import Image
import torch
from protocol import canonical, digest, file_sha, safe_path
from runtime_data import require, integer
from scoring import read_prediction
from sampling import grid, noise, quantize
import checkpoint as ck
import training

RECORD_KEYS = {'id', 'prediction', 'raw_file', 'raw_file_sha256', 'raw_sha256', 'clip_fraction_future', 'noise_seed'}

def settings(seed=152, condition='correct', selection='full', threads=2):
    require(integer(seed, 0, 2**31-1) and integer(threads, 1, 32), 'generation seed/threads')
    require(condition in ['correct', 'mirror'] and selection in ['full', 'diagnostic'], 'condition/selection')
    return {'seed': seed, 'condition': condition, 'selection': selection, 'threads': threads,
            'steps': 8 if selection == 'diagnostic' else 16, 'sampler': 'Euler', 'shift': 1., 'guidance': 1.}

def validate_settings(s):
    require(type(s) is dict and all(k in s for k in ['seed', 'condition', 'selection', 'threads']), 'generation settings')
    require(ck.identity(s) == ck.identity(settings(s['seed'], s['condition'], s['selection'], s['threads'])), 'generation settings differ from frozen plan')

def raw_load(path, rid):
    try:
        value = torch.load(path, map_location='cpu', weights_only=True)
    except (pickle.UnpicklingError, EOFError, IndexError, RuntimeError, ValueError, TypeError, OSError) as exc:
        raise ValueError('invalid raw container: '+type(exc).__name__) from exc
    require(type(value) is dict and set(value) == {'kind', 'id', 'pixels', 'raw_sha256', 'payload_sha256'}, 'raw record fields')
    require(value['kind'] == 'boat152-raw-v1' and value['id'] == rid, 'raw identity')
    require(ck.identity({k: v for k, v in value.items() if k != 'payload_sha256'}) == value['payload_sha256'], 'raw payload digest')
    raw = value['pixels']
    require(isinstance(raw, torch.Tensor) and raw.dtype == torch.float32 and raw.shape == (1, 3, 13, 32, 32) and bool(torch.isfinite(raw).all()), 'finite raw video')
    require(ck.identity(raw) == value['raw_sha256'], 'raw tensor digest')
    return raw

def validate_record(root, record, row, arm, s, data):
    require(type(record) is dict and set(record) == RECORD_KEYS and record['id'] == row['id'], 'completed record fields')
    require(record['raw_file'] == 'raw/'+row['id']+'.pt', 'raw fixed path')
    path = safe_path(root, record['raw_file'])
    require(file_sha(path) == record['raw_file_sha256'], 'raw container digest')
    raw = raw_load(path, row['id'])
    require(ck.identity(raw) == record['raw_sha256'], 'completed tensor binding')
    frames = read_prediction(root, record['prediction'], row, arm, s['condition'])
    expected, fraction = quantize(raw, data.source(row))
    require(np.array_equal(frames, expected), 'raw/PNG conversion differs')
    require(type(record['clip_fraction_future']) is float and math.isfinite(record['clip_fraction_future']) and
            abs(record['clip_fraction_future']-fraction) < 1e-12, 'clipping fraction')
    epsilon, _, seed = noise(s['seed'], row['id'])
    require(record['noise_seed'] == seed and torch.equal(raw[:, :, 0], epsilon[:, :, 0]), 'raw first noise/seed')
    return raw

def export(root, active, row, arm, s):
    root = Path(root)
    raw = active['x']
    frames, fraction = quantize(raw, active['original'].numpy())
    directory = root/'clips'/row['id']
    directory.mkdir(parents=True, exist_ok=False)
    paths, hashes = [], []
    for f, frame in enumerate(frames):
        path = directory/f'frame-{f:03d}.png'
        Image.fromarray(frame).save(path, format='PNG', compress_level=9, optimize=False)
        paths.append(path.relative_to(root).as_posix())
        hashes.append(file_sha(path))
    raw_name = 'raw/'+row['id']+'.pt'
    raw_sha = ck.identity(raw)
    ck.save(root/raw_name, {'kind': 'boat152-raw-v1', 'id': row['id'], 'pixels': raw, 'raw_sha256': raw_sha})
    prediction = {'id': row['id'], 'frames': paths, 'frame_sha256': hashes,
                  'source_sha256': row['source_sha256'], 'condition_sha256': active['condition_sha256'], 'arm': arm}
    return {'id': row['id'], 'prediction': prediction, 'raw_file': raw_name,
            'raw_file_sha256': file_sha(root/raw_name), 'raw_sha256': raw_sha,
            'clip_fraction_future': fraction, 'noise_seed': active['noise_seed']}

def begin(data, row, s):
    source, _ = data.inputs([row], s['condition'])
    original = torch.from_numpy(data.source(row).copy())
    epsilon, stream, seed = noise(s['seed'], row['id'])
    key = 'source_sha256' if s['condition'] == 'correct' else 'mirror_sha256'
    return {'id': row['id'], 'step': 0, 'x': epsilon.clone(), 'x_sha256': ck.identity(epsilon),
            'epsilon': epsilon, 'noise_generator_state': stream, 'noise_seed': seed,
            'condition': source, 'original': original,
            'source_sha256': row['source_sha256'], 'condition_sha256': row[key]}

def capture(model, data, teacher, s, rows, index, completed, active, times, total, counts):
    return ck.clone({'kind': 'generation152-v1', 'source_sha256': ck.source_identity('generation152-v1'),
                     'plan_sha256': ck.plan_identity(), 'runtime': ck.runtime(), 'dataset_sha256': data.identity,
                     'settings': s, 'arm': teacher['settings']['arm'], 'teacher_payload_sha256': teacher['payload_sha256'],
                     'teacher_best_metrics': teacher['best']['metrics'], 'config': model.config,
                     'model': model.state_dict(), 'model_sha256': ck.identity(model.state_dict()),
                     'requests': rows, 'request_index': index, 'completed': completed, 'active': active,
                     'sigma': times, 'total_steps': total, 'counters': counts, 'rng': ck.rng()})

def validate_state(value, data, teacher, s, previous_root):
    required = {'kind', 'source_sha256', 'plan_sha256', 'runtime', 'dataset_sha256', 'settings', 'arm',
                'teacher_payload_sha256', 'teacher_best_metrics', 'config', 'model', 'model_sha256',
                'requests', 'request_index', 'completed', 'active', 'sigma', 'total_steps', 'counters', 'rng'}
    require(type(value) is dict and set(value)-{'payload_sha256'} == required, 'generation state fields')
    validate_settings(s)
    require(value['kind'] == 'generation152-v1' and value['source_sha256'] == ck.source_identity('generation152-v1') and
            value['plan_sha256'] == ck.plan_identity() and value['runtime'] == ck.runtime() and
            value['dataset_sha256'] == data.identity and ck.identity(value['settings']) == ck.identity(s), 'generation provenance/settings')
    require(value['arm'] == teacher['settings']['arm'] and value['teacher_payload_sha256'] == teacher['payload_sha256'] and
            value['teacher_best_metrics'] == teacher['best']['metrics'], 'teacher binding')
    public_digests = {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']}
    model = training.selected_model(teacher, data.identity, public_digests)
    require(ck.identity(value['config']) == ck.identity(model.config) and
            ck.identity(value['model']) == value['model_sha256'] == teacher['best']['model_sha256'], 'selected model binding')
    ck.check_model(model, value['model'])
    rows = data.selected(s['selection'])
    require(value['requests'] == rows, 'frozen generation requests')
    index = value['request_index']
    require(integer(index, 0, len(rows)), 'generation request cursor')
    require(type(value['completed']) is list and len(value['completed']) == index, 'completed prefix length')
    for record, row in zip(value['completed'], rows[:index]):
        validate_record(previous_root, record, row, value['arm'], s, data)
    times = value['sigma']
    require(isinstance(times, torch.Tensor) and times.dtype == torch.float32 and torch.equal(times, grid(s['steps'])), 'Q+1 sigma boundaries')
    active = value['active']
    substep = 0
    if active is not None:
        require(index < len(rows) and type(active) is dict and set(active) == {'id', 'step', 'x', 'x_sha256', 'epsilon', 'noise_generator_state', 'noise_seed', 'condition', 'original', 'source_sha256', 'condition_sha256'}, 'active request fields')
        row = rows[index]
        require(active['id'] == row['id'] and integer(active['step'], 0, s['steps']-1), 'active identity/step')
        substep = active['step']
        expected = begin(data, row, s)
        for key in ['epsilon', 'noise_generator_state', 'condition', 'original']:
            require(isinstance(active[key], torch.Tensor) and active[key].dtype == expected[key].dtype and
                    active[key].shape == expected[key].shape and torch.equal(active[key], expected[key]), 'active '+key)
        for key in ['noise_seed', 'source_sha256', 'condition_sha256']:
            require(active[key] == expected[key], 'active '+key)
        raw = active['x']
        require(isinstance(raw, torch.Tensor) and raw.dtype == torch.float32 and raw.shape == (1, 3, 13, 32, 32) and bool(torch.isfinite(raw).all()), 'active finite video')
        require(ck.identity(raw) == active['x_sha256'] and torch.equal(raw[:, :, 0], expected['epsilon'][:, :, 0]), 'active video/first noise identity')
        if substep == 0:
            require(torch.equal(raw, expected['epsilon']), 'step-zero initial noise')
    expected_total = index*s['steps']+substep
    require(type(value['total_steps']) is int and value['total_steps'] == expected_total, 'total sampling steps')
    expected_counts = {'model_forwards': expected_total, 'requests_started': index+int(active is not None), 'requests_completed': index}
    require(value['counters'] == expected_counts and all(type(n) is int for n in value['counters'].values()), 'generation counters')
    ck.validate_rng(value['rng'])
    return model, rows

def copy_completed(previous_root, root, records):
    previous_root, root = Path(previous_root), Path(root)
    for record in records:
        entries = list(zip(record['prediction']['frames'], record['prediction']['frame_sha256']))
        entries.append((record['raw_file'], record['raw_file_sha256']))
        for name, sha in entries:
            raw = safe_path(previous_root, name).read_bytes()
            require(digest(raw) == sha, 'committed file changed during resume copy')
            target = safe_path(root, name)
            require(not target.exists(), 'resume destination already contains output')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)

@torch.no_grad()
def run(data, teacher, s, root, stop_after=None, pause_boundary='after_begin', resume=None, previous_root=None, checkpoint_callback=None):
    require(data.role == 'generate', 'generation input role')
    validate_settings(s)
    require(pause_boundary in ['after_begin', 'before_next'], 'pause boundary')
    rows = data.selected(s['selection'])
    maximum = len(rows)*s['steps']
    end = maximum if stop_after is None else stop_after
    require(integer(end, 0, maximum), 'absolute sampling stop')
    if resume is None:
        public_digests = {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']}
        model = training.selected_model(teacher, data.identity, public_digests)
        index, total, completed, active = 0, 0, [], None
        times = grid(s['steps'])
        counts = {'model_forwards': 0, 'requests_started': 0, 'requests_completed': 0}
    else:
        require(previous_root is not None, 'resume output root')
        model, rows = validate_state(resume, data, teacher, s, previous_root)
        index, total = resume['request_index'], resume['total_steps']
        require(end >= total, 'generation cannot rewind')
        completed, active = ck.clone(resume['completed']), ck.clone(resume['active'])
        times, counts = resume['sigma'].clone(), dict(resume['counters'])
        copy_completed(previous_root, root, completed)
        ck.restore_rng(resume['rng'])
    arm = teacher['settings']['arm']
    initial = dict(counts)
    def snapshot():
        return capture(model, data, teacher, s, rows, index, completed, active, times, total, counts)
    while index < len(rows):
        row = rows[index]
        if active is None:
            if total == end and pause_boundary == 'before_next':
                break
            active = begin(data, row, s)
            counts['requests_started'] += 1
        if total == end:
            break
        k = active['step']
        _, tokens = data.inputs([row], s['condition'])
        velocity = model(active['x'], active['condition'], tokens, times[k:k+1], arm)
        counts['model_forwards'] += 1
        active['x'][:, :, 1:] += (times[k+1]-times[k])*velocity[:, :, 1:]
        require(bool(torch.isfinite(active['x']).all()), 'nonfinite sampling; incomplete request is not replaced')
        active['step'] += 1
        active['x_sha256'] = ck.identity(active['x'])
        total += 1
        if active['step'] == s['steps']:
            completed.append(export(root, active, row, arm, s))
            index += 1
            counts['requests_completed'] += 1
            active = None
            if checkpoint_callback:
                checkpoint_callback(snapshot())
    state = snapshot()
    physical = {k: counts[k]-initial[k] for k in counts}
    return state, physical
