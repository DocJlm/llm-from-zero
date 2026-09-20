"""Original, bounded CPU arithmetic for Muon and K2 QK-Clip.

Not K2 training code. Fixed small matrices; no model weights or upstream imports.
NS precision is chosen explicitly; the full report recipe is not reconstructed.
"""

from dataclasses import dataclass
import math

import torch


def matrix(x, name='matrix'):
    if not isinstance(x, torch.Tensor) or x.ndim != 2 or min(x.shape) < 1:
        raise ValueError(f'{name} must be a nonempty 2D tensor.')
    if x.device.type != 'cpu' or not x.is_floating_point() or not bool(torch.isfinite(x).all()):
        raise ValueError(f'{name} must be a finite floating-point CPU tensor.')


def partial_polar(x, tolerance=1e-12):
    """Reduced SVD, with singular values <= the declared tolerance mapped to zero."""
    matrix(x)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('tolerance must be finite and nonnegative.')
    u, singular, vh = torch.linalg.svd(x.double(), full_matrices=False)
    return (u * (singular > tolerance).double()) @ vh


def newton_schulz(x, steps=5, eps=1e-7, dtype=torch.float64):
    """Fifth-degree odd polynomial; transpose tall input to form the smaller Gram.

    dtype controls actual CPU arithmetic, including bf16 when requested.
    This finite polynomial does not return an exactly orthogonal matrix.
    """
    matrix(x)
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 0:
        raise ValueError('steps must be a nonnegative integer.')
    if dtype not in (torch.float64, torch.float32, torch.bfloat16):
        raise ValueError('This lab supports float64, float32 and bfloat16.')
    if not math.isfinite(eps) or eps <= 0:
        raise ValueError('eps must be finite and positive.')
    y = x.to(dtype)
    transposed = y.shape[0] > y.shape[1]
    if transposed:
        y = y.T
    y = y / (torch.linalg.vector_norm(y) + eps)
    for _ in range(steps):
        gram = y @ y.T
        polynomial = -4.775 * gram + 2.0315 * (gram @ gram)
        y = 3.4445 * y + polynomial @ y
    y = y.T if transposed else y
    if not bool(torch.isfinite(y).all()):
        raise FloatingPointError('NS result is nonfinite; inspect precision and input scale.')
    return y


def rms(x):
    return torch.sqrt(torch.mean(x.double().square()))


def k2_shape_scale(direction):
    matrix(direction)
    return 0.2 * math.sqrt(max(direction.shape)) * direction


def momentum_direction(gradient, previous, mu=.95, steps=5):
    """K2 Algorithm 1's simple momentum convention, not the author's Nesterov variant."""
    matrix(gradient, 'gradient')
    matrix(previous, 'previous momentum')
    if previous.shape != gradient.shape or not 0 <= mu < 1:
        raise ValueError('Matching shapes and momentum 0 <= mu < 1 are required.')
    updated = mu * previous.double() + gradient.double()
    return k2_shape_scale(newton_schulz(updated, steps=steps)), updated


def adam_first_direction(gradient, eps=1e-8):
    """Closed form after bias correction at step one, starting from zero moments."""
    matrix(gradient, 'gradient')
    if not math.isfinite(eps) or eps <= 0:
        raise ValueError('eps must be finite and positive.')
    return gradient.double() / (gradient.double().abs() + eps)


@dataclass
class MLAWeights:
    qc: torch.Tensor  # [H, Dc, Din]
    kc: torch.Tensor  # [H, Dc, Din]; toy compressed-input dimension equals Din
    qr: torch.Tensor  # [H, 2, Din]
    kr_shared: torch.Tensor  # [2, Din], shared across heads


def _validate_weights(w):
    if w.qc.ndim != 3 or w.kc.shape != w.qc.shape:
        raise ValueError('Content Q/K weights must share [H,Dc,Din] shape.')
    h, dc, din = w.qc.shape
    if min(h, dc, din) < 1 or w.qr.shape != (h, 2, din) or w.kr_shared.shape != (2, din):
        raise ValueError('Rotary branch has two channels; shared K has no head axis.')
    for x in (w.qc, w.kc, w.qr, w.kr_shared):
        if x.device.type != 'cpu' or x.dtype != torch.float64 or not bool(torch.isfinite(x).all()):
            raise ValueError('Toy MLA weights must be finite float64 CPU tensors.')


def toy_attention_scores(w, inputs, angles):
    """Actual small Q/K projections and 2D position rotations; no softmax/value path.

    Returns [H,T,T] unmasked scores, divided by sqrt(Dc+2).
    Identical toy hidden/latent inputs are a deliberate simplification of MLA.
    """
    _validate_weights(w)
    matrix(inputs, 'inputs')
    if inputs.dtype != torch.float64 or inputs.shape[1] != w.qc.shape[2]:
        raise ValueError('inputs must be float64 [T,Din].')
    if angles.shape != (inputs.shape[0],) or angles.dtype != torch.float64 or angles.device.type != 'cpu' or not bool(torch.isfinite(angles).all()):
        raise ValueError('angles must be finite float64 [T] on CPU.')
    qc = torch.einsum('td,hcd->htc', inputs, w.qc)
    kc = torch.einsum('td,hcd->htc', inputs, w.kc)
    qr = torch.einsum('td,hrd->htr', inputs, w.qr)
    kr = inputs @ w.kr_shared.T
    cosine, sine = angles.cos(), angles.sin()

    def rotate(y):
        return torch.stack((y[..., 0] * cosine - y[..., 1] * sine,
                            y[..., 0] * sine + y[..., 1] * cosine), dim=-1)

    qr, kr = rotate(qr), rotate(kr)
    return (qc @ kc.transpose(-1, -2) + qr @ kr.T) / math.sqrt(qc.shape[-1] + 2)


def causal_head_max(scores):
    if scores.ndim != 3 or scores.shape[-1] != scores.shape[-2] or min(scores.shape) < 1 or not bool(torch.isfinite(scores).all()):
        raise ValueError('scores must be finite [H,T,T].')
    valid = torch.ones(scores.shape[-2:], dtype=torch.bool).tril()
    return scores.masked_fill(~valid, -torch.inf).amax(dim=(-2, -1))


def clip_weights(weights, observed_max, threshold=100.):
    """Scale parameters using a supplied old-forward statistic. Return new tensors.

    No claim that the next forward pass is universally bounded by threshold.
    """
    _validate_weights(weights)
    if observed_max.shape != (weights.qc.shape[0],) or observed_max.dtype != torch.float64 or not bool(torch.isfinite(observed_max).all()):
        raise ValueError('observed_max must be finite float64 [H].')
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError('threshold must be finite and positive.')
    gamma = torch.ones_like(observed_max)
    active = observed_max > threshold
    gamma[active] = threshold / observed_max[active]
    scaled = MLAWeights(weights.qc * gamma.sqrt()[:, None, None],
                        weights.kc * gamma.sqrt()[:, None, None],
                        weights.qr * gamma[:, None, None], weights.kr_shared.clone())
    return scaled, gamma


def toy_weights():
    def t(data):
        return torch.tensor(data, dtype=torch.float64)
    return MLAWeights(t([[[20, 5]], [[2, 1]]]), t([[[20, 3]], [[3, 1]]]),
                      t([[[10, 0], [0, 10]], [[1, 0], [0, 1]]]), t([[4, 0], [0, 4]]))


def squared_policy_residual(logits, old_probability, rewards, tau=.2):
    """K2 p13 on a fixed complete two-or-more-outcome toy distribution.

    Rewards and old policy are held fixed. This is not full sampled-sequence RL.
    """
    if logits.ndim != 1 or logits.numel() < 2 or old_probability.shape != logits.shape or rewards.shape != logits.shape:
        raise ValueError('Matching vectors of at least two outcomes are required.')
    if any(x.dtype != torch.float64 or x.device.type != 'cpu' or not bool(torch.isfinite(x).all()) for x in (logits, old_probability, rewards)):
        raise ValueError('Policy arithmetic requires finite float64 CPU vectors.')
    if bool((old_probability <= 0).any()) or abs(float(old_probability.sum()) - 1) > 1e-12 or not math.isfinite(tau) or tau <= 0:
        raise ValueError('Old probabilities must be positive and sum to one; tau > 0.')
    advantage = rewards.detach() - rewards.detach().mean()
    residual = advantage - tau * (torch.log_softmax(logits, dim=0) - old_probability.detach().log())
    return residual.square().mean()


def storage_ledger():
    """BF16 weights and FP32 gradients only; no executable hardware recommendation."""
    parameters = 1_043_000_000_000
    return {'parameters': parameters, 'weight_bytes': parameters * 2, 'gradient_bytes': parameters * 4,
            'combined_decimal_TB': parameters * 6 / 1e12,
            'ideal_256_way_decimal_GB': parameters * 6 / 256 / 1e9,
            'ideal_256_way_GiB': parameters * 6 / 256 / 2**30}
