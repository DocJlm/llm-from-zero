"""Original small pre-LN decoder with explicit causal attention."""
import math
import torch
from torch import nn
from torch.nn import functional as F


class Block(nn.Module):
    def __init__(self, width, heads):
        super().__init__()
        if width % heads:
            raise ValueError("width must be divisible by heads")
        self.heads = heads
        self.norm_attention = nn.LayerNorm(width, eps=1e-5)
        self.qkv = nn.Linear(width, 3 * width)
        self.attention_output = nn.Linear(width, width)
        self.norm_ffn = nn.LayerNorm(width, eps=1e-5)
        self.expand = nn.Linear(width, 4 * width)
        self.contract = nn.Linear(4 * width, width)

    def forward(self, x):
        batch, length, width = x.shape
        q, k, v = self.qkv(self.norm_attention(x)).chunk(3, dim=-1)
        q, k, v = [
            t.reshape(batch, length, self.heads, width // self.heads).transpose(1, 2)
            for t in (q, k, v)
        ]
        scores = q @ k.transpose(-2, -1) / math.sqrt(width // self.heads)
        future = torch.ones(length, length, dtype=torch.bool, device=x.device).triu(1)
        weights = scores.masked_fill(future, float("-inf")).softmax(dim=-1)
        attended = (weights @ v).transpose(1, 2).contiguous().reshape(batch, length, width)
        x = x + self.attention_output(attended)
        return x + self.contract(F.gelu(self.expand(self.norm_ffn(x)), approximate="none"))


class Decoder(nn.Module):
    def __init__(self, profile):
        super().__init__()
        self.context = profile["context"]
        width = profile["width"]
        self.tokens = nn.Embedding(259, width)
        self.positions = nn.Embedding(self.context, width)
        self.blocks = nn.ModuleList([Block(width, profile["heads"]) for _ in range(profile["layers"])])
        self.final_norm = nn.LayerNorm(width, eps=1e-5)
        for module in self.modules():
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, mean=0.0, std=0.02)
                if isinstance(module, nn.Linear):
                    nn.init.zeros_(module.bias)

    def forward(self, ids):
        if ids.ndim != 2 or not 0 < ids.shape[1] <= self.context:
            raise ValueError("expected [batch, 1..context] token IDs")
        x = self.tokens(ids) + self.positions(torch.arange(ids.shape[1], device=ids.device))
        for block in self.blocks:
            x = block(x)
        return F.linear(self.final_norm(x), self.tokens.weight)


def expected_parameters(profile):
    d, n, length = profile["width"], profile["layers"], profile["context"]
    return 259*d + length*d + n*(12*d*d + 13*d) + 2*d
