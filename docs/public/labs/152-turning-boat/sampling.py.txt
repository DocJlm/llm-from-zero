"""Shared deterministic Euler primitives; no targets, renderer or scorer imports."""
import numpy as np
import torch
from protocol import canonical, digest
from runtime_data import require, integer

def grid(steps):
    require(integer(steps, 1, 128), 'Euler steps')
    return torch.linspace(1., 0., steps + 1, dtype=torch.float32)

def noise(seed, rid):
    require(integer(seed, 0, 2**31 - 1), 'sampling seed')
    derived = int(digest(canonical({'version': 'boat152-sample-v1', 'seed': seed, 'id': rid}))[:16], 16) % (2**63 - 1)
    generator = torch.Generator().manual_seed(derived)
    value = torch.randn((1, 3, 13, 32, 32), generator=generator, dtype=torch.float32)
    return value, generator.get_state(), derived

def quantize(raw, original):
    require(isinstance(raw, torch.Tensor) and raw.dtype == torch.float32 and raw.shape == (1, 3, 13, 32, 32) and bool(torch.isfinite(raw).all()), 'finite raw video')
    require(isinstance(original, np.ndarray) and original.dtype == np.uint8 and original.shape == (32, 32, 3), 'original first frame')
    array = raw.detach().cpu().numpy()[0].transpose(1, 2, 3, 0)
    result = np.rint((np.clip(array, np.float32(-1), np.float32(1)) + np.float32(1)) * np.float32(127.5)).astype(np.uint8)
    result[0] = original
    fraction = float(np.count_nonzero(np.abs(array[1:]) > 1) / array[1:].size)
    return result, fraction

@torch.no_grad()
def batch_sample(model, rows, source, tokens, seed, steps, arm, counters):
    values = [noise(seed, r['id'])[0] for r in rows]
    value = torch.cat(values)
    first = value[:, :, 0].clone()
    times = grid(steps)
    for k in range(steps):
        velocity = model(value, source, tokens, times[k].expand(len(rows)), arm)
        counters['validation_forwards'] += 1
        value[:, :, 1:] += (times[k + 1] - times[k]) * velocity[:, :, 1:]
        require(bool(torch.isfinite(value).all()), 'nonfinite validation generation')
    require(torch.equal(value[:, :, 0], first), 'first noise placeholder changed')
    return value
