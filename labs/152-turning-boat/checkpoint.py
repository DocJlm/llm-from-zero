"""Local tensor/primitive checkpoints. Integrity digests are not authentication."""
from pathlib import Path
import json, math, pickle, random, sys
import numpy as np
import torch
from protocol import ROOT, canonical, digest, file_sha
from runtime_data import require

COMMON = ['protocol.py', 'data-spec-v1.json', 'model-spec-v1.json', 'model.py',
          'scoring.py', 'read_audit.py', 'runtime_data.py', 'checkpoint.py', 'sampling.py']

def tree(value):
    if isinstance(value, torch.Tensor):
        raw = value.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()
        return {'dtype': str(value.dtype), 'shape': list(value.shape), 'sha256': digest(raw)}
    if isinstance(value, dict):
        require(all(type(k) in [str, int] for k in value), 'state key type')
        return {'dict': [[tree(k), tree(v)] for k, v in sorted(value.items(), key=lambda kv: (type(kv[0]).__name__, repr(kv[0]))) ]}
    if isinstance(value, (list, tuple)):
        return {'tuple' if isinstance(value, tuple) else 'list': [tree(v) for v in value]}
    require(value is None or type(value) in [str, int, float, bool], 'primitive state type')
    require(type(value) is not float or math.isfinite(value), 'finite state metadata')
    return value

def identity(value):
    return digest(canonical(tree(value)))

def clone(value):
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().clone()
    if isinstance(value, dict):
        return {k: clone(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clone(v) for v in value]
    if isinstance(value, tuple):
        return tuple(clone(v) for v in value)
    return value

def source_identity(kind):
    extra = {'training152-v1': ['training.py', 'train.py'],
             'generation152-v1': ['training.py', 'train.py', 'generation.py', 'generate.py'],
             'evaluation152-v1': ['evaluate.py']}
    require(kind in extra, 'state kind')
    return digest(canonical({n: file_sha(ROOT / n) for n in COMMON + extra[kind]}))

def plan_identity():
    return digest(canonical({n: file_sha(ROOT / n) for n in ['plan-v1.json', 'diagnostic-requests-v1.json']}))

def runtime():
    return {'python': sys.version.split()[0], 'torch': str(torch.__version__),
            'numpy': np.__version__, 'device': 'cpu', 'dtype': 'torch.float32',
            'threads': torch.get_num_threads(), 'deterministic': torch.are_deterministic_algorithms_enabled()}

def setup(seed, threads=2):
    torch.set_num_threads(threads)
    torch.set_default_dtype(torch.float32)
    torch.use_deterministic_algorithms(True)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

def validate_generator(state):
    require(isinstance(state, torch.Tensor) and state.dtype == torch.uint8 and
            state.shape == torch.Generator().get_state().shape, 'generator state')
    torch.Generator().set_state(state)

def rng():
    n = np.random.get_state()
    return {'python': random.getstate(), 'torch': torch.get_rng_state(),
            'numpy': {'algorithm': n[0], 'keys': torch.tensor(n[1].astype(np.int64)),
                      'position': int(n[2]), 'has_gauss': int(n[3]), 'cached_gaussian': float(n[4])}}

def validate_rng(value):
    require(type(value) is dict and set(value) == {'python', 'torch', 'numpy'}, 'RNG fields')
    random.Random().setstate(value['python'])
    validate_generator(value['torch'])
    n = value['numpy']
    require(type(n) is dict and set(n) == {'algorithm', 'keys', 'position', 'has_gauss', 'cached_gaussian'} and n['algorithm'] == 'MT19937', 'NumPy RNG schema')
    keys = n['keys']
    require(isinstance(keys, torch.Tensor) and keys.dtype == torch.int64 and keys.shape == (624,) and
            bool(((keys >= 0) & (keys < 2**32)).all()), 'NumPy RNG keys')
    require(type(n['position']) is int and 0 <= n['position'] <= 624 and
            type(n['has_gauss']) is int and n['has_gauss'] in [0, 1] and
            type(n['cached_gaussian']) in [float, int] and math.isfinite(n['cached_gaussian']), 'NumPy RNG cursor')

def restore_rng(value):
    validate_rng(value)
    random.setstate(value['python'])
    torch.set_rng_state(value['torch'])
    n = value['numpy']
    np.random.set_state((n['algorithm'], n['keys'].numpy().astype(np.uint32), n['position'], n['has_gauss'], n['cached_gaussian']))

def save(path, payload):
    path = Path(path)
    require(not path.exists(), 'checkpoint exists')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name('.' + path.name + '.tmp')
    require(not temp.exists() and 'payload_sha256' not in payload, 'partial or already sealed state')
    value = clone(payload)
    value['payload_sha256'] = identity(value)
    torch.save(value, temp)
    temp.replace(path)
    return value['payload_sha256']

def load(path, kind):
    try:
        value = torch.load(path, map_location='cpu', weights_only=True)
    except (pickle.UnpicklingError, EOFError, IndexError, RuntimeError, ValueError, TypeError, OSError) as exc:
        raise ValueError('invalid checkpoint container: ' + type(exc).__name__) from exc
    require(type(value) is dict and value.get('kind') == kind and 'payload_sha256' in value, 'checkpoint kind')
    require(identity({k: v for k, v in value.items() if k != 'payload_sha256'}) == value['payload_sha256'], 'payload digest')
    require(value.get('source_sha256') == source_identity(kind) and
            value.get('plan_sha256') == plan_identity() and value.get('runtime') == runtime(), 'source/plan/runtime identity')
    return value

def check_model(model, state):
    expected = model.state_dict()
    require(type(state) is dict and set(state) == set(expected), 'model state fields')
    for key, value in state.items():
        require(isinstance(value, torch.Tensor) and value.dtype == expected[key].dtype and
                value.shape == expected[key].shape and bool(torch.isfinite(value).all()), 'model tensor: ' + key)
    model.load_state_dict(state, strict=True)

def restore_model(config, state):
    from model import BoatFlow, DEFAULT_CONFIG
    require(canonical(config) == canonical(DEFAULT_CONFIG), 'default Lab152 model configuration')
    with torch.random.fork_rng(devices=[]):
        model = BoatFlow(config)
    check_model(model, state)
    return model
