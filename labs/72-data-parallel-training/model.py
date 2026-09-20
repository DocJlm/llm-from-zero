"""A 54-parameter bigram model; only the numerical entry point imports this file."""

import torch
from torch import nn
from torch.nn import functional as F


class Bigram(nn.Module):
    def __init__(self, offset=0.0):
        super().__init__()
        # Empty Modules do not call Embedding/Linear random initialisers.
        self.embedding = nn.Module()
        self.head = nn.Module()
        values = [(j % 7 - 3) / 16 + offset for j in range(54)]
        self.embedding.weight = nn.Parameter(
            torch.tensor(values[:24], dtype=torch.float64, device="cpu").reshape(6, 4))
        self.head.weight = nn.Parameter(
            torch.tensor(values[24:48], dtype=torch.float64, device="cpu").reshape(6, 4))
        self.head.bias = nn.Parameter(
            torch.tensor(values[48:], dtype=torch.float64, device="cpu"))

    def forward(self, x):
        hidden = F.embedding(x, self.embedding.weight, padding_idx=None)
        return F.linear(hidden, self.head.weight, self.head.bias)


def token_cross_entropy(logits, targets):
    # The class axis is the last dimension, not dimension 1 of [B, 3, 6].
    return F.cross_entropy(logits.reshape(-1, 6), targets.reshape(-1),
                           reduction="none").reshape_as(targets)


def snapshot(model, gradients=False):
    """Independent Python-number copies; later step() cannot mutate evidence."""
    result = {}
    for name, parameter in model.named_parameters():
        tensor = parameter.grad if gradients else parameter
        if tensor is None:
            raise ValueError(f"missing gradient for {name}")
        if tuple(tensor.shape) != tuple(parameter.shape):
            raise ValueError(f"shape mismatch for {name}")
        if tensor.dtype != torch.float64 or tensor.device.type != "cpu":
            raise ValueError(f"unexpected dtype/device for {name}")
        if not bool(torch.isfinite(tensor).all().item()):
            raise ValueError(f"non-finite values for {name}")
        result[name] = {"shape": list(tensor.shape), "dtype": "float64", "device": "cpu",
                        "values": tensor.detach().reshape(-1).tolist()}
    return result


def tensor_numbers(tensor):
    if not bool(torch.isfinite(tensor).all().item()):
        raise ValueError("non-finite tensor evidence")
    return tensor.detach().tolist()
