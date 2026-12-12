"""Hold two frames fixed and test which operations depend on the batch width."""
import argparse
import json
import math

import torch
from torch import nn


def make_attention():
    # With one coordinate the head scaling is 1. All four projections are identities.
    layer = nn.MultiheadAttention(1, 1, dropout=0, bias=False, batch_first=True, dtype=torch.float64)
    with torch.no_grad():
        layer.in_proj_weight.fill_(1)
        layer.out_proj.weight.fill_(1)
    return layer.eval().requires_grad_(False)


def forward(layer, frames, lengths, hide_keys, pool_valid):
    if frames.ndim != 3 or frames.shape[2] != 3 or not torch.isfinite(frames).all():
        raise ValueError("expected finite [batch,time,3] input")
    batch, width, _ = frames.shape
    if lengths.dtype != torch.long or lengths.shape != (batch,) or not ((lengths > 0) & (lengths <= width)).all():
        raise ValueError("provide one positive integer length per row, at most the padded width")
    valid = torch.arange(width)[None,:] < lengths[:,None]
    q, k, v = frames.split(1, dim=-1)
    h, _ = layer(q, k, v, key_padding_mask=~valid if hide_keys else None, need_weights=True)
    h = h.squeeze(-1)
    if pool_valid:
        return h, h.masked_fill(~valid, 0).sum(dim=1)/lengths
    return h, h.mean(dim=1)


def experiment(width=4, pad=0.0):
    if type(width) is not int or not 2 <= width <= 32 or not math.isfinite(pad) or abs(pad)>20:
        raise ValueError("choose a width from 2 to 32 and a finite fill between -20 and 20")
    layer = make_attention()
    # The columns are query, key and value. Only the first two rows of this clip exist.
    clip = torch.tensor([[1.,1.,10.],[2.,2.,20.]],dtype=torch.float64)
    _, single = forward(layer, clip[None], torch.tensor([2]), False, False)
    batch = torch.full((2,width,3),pad,dtype=torch.float64)
    batch[0,:2] = clip
    batch[1] = torch.arange(3*width).reshape(width,3)/10
    batch.requires_grad_(True)
    lengths = torch.tensor([2,width])
    runs = {}
    for name, keys, pool in (("neither",False,False), ("keys",True,False),
                             ("pool",False,True), ("both",True,True)):
        hidden, means = forward(layer, batch, lengths, keys, pool)
        grad, = torch.autograd.grad(means[0], batch)
        # Changing the neighbor without changing its length is a separate control.
        other = batch.detach().clone()
        other[1] *= -2
        _, changed = forward(layer, other, lengths, keys, pool)
        torch.testing.assert_close(changed[0],means[0],atol=1e-12,rtol=0)
        if torch.count_nonzero(grad[1]):
            raise RuntimeError("one example influenced the other")
        if keys and pool:
            torch.testing.assert_close(means[0],single[0],atol=1e-12,rtol=0)
            if torch.count_nonzero(grad[0,2:]):
                raise RuntimeError("padding influenced the masked result")
        runs[name] = dict(first_two=hidden[0,:2].tolist(),
                          first_extra=hidden[0,2].item() if width>2 else None,
                          mean=means[0].item(),gap_from_single=(means[0]-single[0]).item(),
                          padded_gradient_l1=grad[0,2:].abs().sum().item())
    return dict(width=width,pad=pad,alone=single[0].item(),cases=runs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=4, help="total width including the two real frames")
    parser.add_argument("--pad", type=float, default=0., help="finite fill for the extra q, k and v entries")
    args = parser.parse_args()
    torch.set_num_threads(1)
    try:
        print(json.dumps(experiment(args.width,args.pad),indent=2,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
