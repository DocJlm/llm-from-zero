"""The two FP32 noise predictors in the Lab108 B-v1 specification."""
from collections import OrderedDict
import math

import torch
from torch import nn
from torch.nn import functional as F

from b_materials import variables


class TimeFeatures(nn.Module):
    def __init__(self, width):
        super().__init__()
        frequency = torch.exp(-math.log(10000) * torch.arange(16, dtype=torch.float32) / 15)
        self.register_buffer("frequency", frequency, persistent=False)
        self.fc1 = nn.Linear(32, width)
        self.fc2 = nn.Linear(width, width)

    def forward(self, k):
        phase = k[:, None] * self.frequency
        features = torch.cat((phase.sin(), phase.cos()), dim=1)
        return self.fc2(F.silu(self.fc1(features)))


class PointDenoiser(nn.Module):
    def __init__(self):
        super().__init__()
        self.time = TimeFeatures(128)
        self.state = nn.Sequential(OrderedDict([
            ("fc1", nn.Linear(130, 128)), ("act1", nn.SiLU()),
            ("fc2", nn.Linear(128, 128)), ("act2", nn.SiLU()), ("out", nn.Linear(128, 2)),
        ]))

    def forward(self, x, k):
        return self.state(torch.cat((x, self.time(k)), dim=1))


class ResidualBlock(nn.Module):
    def __init__(self, channels, output):
        super().__init__()
        self.norm1 = nn.GroupNorm(4, channels, eps=1e-5)
        self.conv1 = nn.Conv2d(channels, output, 3, padding=1)
        self.time = nn.Linear(64, output)
        self.norm2 = nn.GroupNorm(4, output, eps=1e-5)
        self.conv2 = nn.Conv2d(output, output, 3, padding=1)
        self.shortcut = nn.Identity() if channels == output else nn.Conv2d(channels, output, 1)

    def forward(self, x, time):
        hidden = self.conv1(F.silu(self.norm1(x))) + self.time(F.silu(time))[:, :, None, None]
        return self.shortcut(x) + self.conv2(F.silu(self.norm2(hidden)))


class StripeDenoiser(nn.Module):
    def __init__(self):
        super().__init__()
        self.time = TimeFeatures(64)
        self.stem = nn.Conv2d(1, 16, 3, padding=1)
        self.down = ResidualBlock(16, 16)
        self.downsample = nn.Conv2d(16, 32, 3, padding=1, stride=2)
        self.mid = ResidualBlock(32, 32)
        self.upsample = nn.Conv2d(32, 16, 3, padding=1)
        self.up = ResidualBlock(32, 16)
        self.out = nn.Sequential(OrderedDict([
            ("norm", nn.GroupNorm(4, 16, eps=1e-5)), ("act", nn.SiLU()), ("conv", nn.Conv2d(16, 1, 3, padding=1)),
        ]))

    def forward(self, x, k):
        time = self.time(k)
        skip = self.down(self.stem(x), time)
        mid = self.mid(self.downsample(skip), time)
        high = self.upsample(F.interpolate(mid, scale_factor=2, mode="nearest"))
        return self.out(self.up(torch.cat((high, skip), dim=1), time))


@torch.no_grad()
def initialize(task, generator):
    model = {"B1": PointDenoiser, "B2": StripeDenoiser}[task]()
    registered = list(model.named_parameters())
    for (name, parameter), row in zip(registered, variables(task), strict=True):
        if name != row["name"] or list(parameter.shape) != row["shape"]:
            raise ValueError("Frozen parameter layout differs at " + name)
        owner, kind = name.rsplit(".", 1)
        layer = model.get_submodule(owner)
        if isinstance(layer, nn.GroupNorm):
            parameter.fill_(1.0 if kind == "weight" else 0.0)
        else:
            bound = 1 / math.sqrt(layer.weight[0].numel())
            parameter.uniform_(-bound, bound, generator=generator)
    return model
