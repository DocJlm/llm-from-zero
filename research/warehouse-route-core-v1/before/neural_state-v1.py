"""CPU-only tensor/primitive state integrity and atomic local checkpoint writes."""
from pathlib import Path
import hashlib,json,math,os
import torch


def tree_hash(value):
    h = hashlib.sha256()
    def visit(x):
        if isinstance(x, torch.Tensor):
            v = x.detach().cpu().contiguous(); h.update(b'tensor'); h.update(str(v.dtype).encode()); h.update(str(tuple(v.shape)).encode()); h.update(v.numpy().tobytes())
        elif isinstance(x, dict):
            h.update(b'dict')
            for k in sorted(x, key=lambda k: (type(k).__name__, str(k))): visit(k); visit(x[k])
        elif isinstance(x, (list, tuple)):
            h.update(type(x).__name__.encode()); h.update(str(len(x)).encode())
            for y in x: visit(y)
        elif x is None or type(x) in (str, int, float, bool):
            if type(x) is float and not math.isfinite(x): raise ValueError('non-finite state')
            h.update(type(x).__name__.encode()); h.update(json.dumps(x, ensure_ascii=False).encode())
        else: raise TypeError(type(x))
    visit(value); return h.hexdigest()


def save_state(path, payload):
    p = Path(path); tmp = p.with_name(p.name+'.tmp')
    torch.save({'payload': payload, 'sha256': tree_hash(payload)}, tmp); os.replace(tmp, p)


def load_state(path):
    envelope = torch.load(path, map_location='cpu', weights_only=True)
    if set(envelope) != {'payload', 'sha256'} or tree_hash(envelope['payload']) != envelope['sha256']:
        raise ValueError('state integrity mismatch')
    return envelope['payload']


def atomic_json(path, data):
    p = Path(path); tmp = p.with_name(p.name+'.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf8', newline='\n')
    os.replace(tmp, p)
