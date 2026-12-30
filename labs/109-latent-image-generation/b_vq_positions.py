"""Compare the two saved G-VQ grids. No optimizer update or retraining."""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
GATE = HERE.parents[1] / 'research/first-edition-review/part16-latent-gates/G-VQ'


def check(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected input: ' + path.name)


@torch.inference_mode()
def compare():
    check(HERE / 'b_models.py', '3b3a88cb21367b0075ccca5a1be2415694eacfb492a611e943e8608c60ac2893')
    check(GATE / 'model.pt', '161b1eb93bbb3647735b15e346f96dbaa6bcfad4743e9e7a17b24f123908877a')
    check(GATE / 'probe.npz', '498db2a910396cea07cd208df21f0acc4dfeaa90129beb16d69785764675ae4c')
    from b_models import FirstStage
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    model = FirstStage('VQ').eval()
    model.load_state_dict(torch.load(GATE / 'model.pt', map_location='cpu', weights_only=True))
    with np.load(GATE / 'probe.npz', allow_pickle=False) as batch:
        codes = torch.from_numpy(batch['indices'])
        actual = model.encode(torch.from_numpy(batch['images']))
        assert codes.shape == (2, 8, 8) and torch.equal(codes, actual['indices'])
        vectors = model.codebook(codes).permute(0, 3, 1, 2)
        assert np.array_equal(vectors.numpy(), batch['chosen'])
        # The straight-through expression can have a small rounding residue.
        assert torch.allclose(vectors, actual['latent'], atol=1e-6, rtol=0)
    original = model.decoder(vectors)
    trials = []
    for other in [(2, 1), (1, 3)]:
        moved = codes.clone()
        y, x = other
        moved[0, 1, 1] = codes[0, y, x]
        moved[0, y, x] = codes[0, 1, 1]
        for a, b in zip(codes, moved, strict=True):
            assert torch.equal(a.flatten().sort().values, b.flatten().sort().values)
        output = model.decoder(model.codebook(moved).permute(0, 3, 1, 2))
        assert torch.equal(output[1], original[1])
        delta = (output[0].double() - original[0].double()).abs()
        assert delta.shape == (3, 32, 32) and torch.isfinite(delta).all()
        trials.append(dict(other=list(other), code=int(codes[0, y, x]),
                           changes=int((codes != moved).sum()), mae=delta.mean().item(),
                           maximum=delta.max().item()))
    assert trials[0]['mae'] == 0 and trials[1]['mae'] > 0
    return dict(grids=codes.tolist(), anchor=[1, 1], trials=trials)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    print(json.dumps(compare(), allow_nan=False, indent=2))
