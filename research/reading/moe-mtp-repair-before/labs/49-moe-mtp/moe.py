"""Explicit dispatch, retained softmax gates, and local capacity; no training."""
import torch
import torch.nn.functional as F
from common import tensor


def make_parameters(config):
    c = config["moe"]
    a, b = tensor(c["w1_base"]), tensor(c["w2_base"])
    return {
        "x": tensor(c["x"], True),
        "router": tensor(c["router"], True),
        "w1": torch.stack([(e + 1) / c["w1_scale_divisor"] * a for e in range(c["experts"])]).requires_grad_(True),
        "w2": torch.stack([(e + 1) / c["w2_scale_divisor"] * b for e in range(c["experts"])]).requires_grad_(True),
    }


def forward(parameters, k=1, normalize=False, capacity=None, valid=None, dense=False):
    x, router, w1, w2 = (parameters[n] for n in ("x", "router", "w1", "w2"))
    if x.ndim != 2 or router.ndim != 2 or w1.ndim != 3 or w2.ndim != 3:
        raise ValueError("Expected x[S,d], router[d,E], w1[E,d,m], w2[E,m,d]")
    s, d = x.shape
    e = router.shape[1]
    if router.shape[0] != d or w1.shape[:2] != (e, d) or w2.shape != (e, w1.shape[2], d):
        raise ValueError("Expert and router dimensions disagree")
    if any(z.dtype != torch.float64 or z.device.type != "cpu" or not torch.isfinite(z).all() for z in (x, router, w1, w2)):
        raise ValueError("This mechanism contract requires finite CPU float64 inputs")
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= e:
        raise ValueError("k must be an integer between1 and E")
    if capacity is not None and (isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0 or k != 1):
        raise ValueError("Capacity fixture requires Top1 and an integer capacity>=0")
    if valid is None:
        valid = torch.ones(s, dtype=torch.bool)
    if valid.shape != (s,) or valid.dtype != torch.bool or not valid.any():
        raise ValueError("valid must contain at least one valid token in shape[S]")
    rows = valid.nonzero(as_tuple=True)[0]
    inp = x[rows]
    probabilities = torch.softmax(inp @ router, dim=-1)
    # Stable sort specifies tie behavior; topk alone need not preserve tied IDs.
    ids = torch.argsort(probabilities, dim=-1, descending=True, stable=True)[:, :k]
    chosen = F.one_hot(ids, num_classes=e).sum(dim=1).bool()
    weights = probabilities * chosen
    if normalize:
        weights = weights / weights.sum(dim=-1, keepdim=True)
    positions = chosen.long().cumsum(dim=0) - chosen.long()
    accepted = chosen if capacity is None else chosen & (positions < capacity)
    weights = weights * accepted
    if dense:
        hidden = torch.relu(torch.einsum("sd,edm->sem", inp, w1))
        expert_y = torch.einsum("sem,emd->sed", hidden, w2)
        branch = torch.einsum("se,sed->sd", weights, expert_y)
    else:
        branch = torch.zeros_like(inp)
        for expert in range(e):
            selected = accepted[:, expert].nonzero(as_tuple=True)[0]
            if selected.numel():
                values = torch.relu(inp[selected] @ w1[expert]) @ w2[expert]
                branch = branch.index_add(0, selected, values * weights[selected, expert, None])
    y = x + torch.zeros_like(x).index_add(0, rows, branch)
    return y, {"probabilities": probabilities, "ids": ids, "gates": weights, "selected": chosen,
               "accepted": accepted, "positions": positions, "valid_rows": rows,
               "load_before_capacity": chosen.sum(0), "load_after_capacity": accepted.sum(0),
               "dropped_rows": rows[(chosen.sum(1) > 0) & (accepted.sum(1) == 0)]}


def primary_loss(y, valid=None):
    if valid is not None:
        y = y[valid]
    if y.numel() == 0:
        raise ValueError("No effective elements for primary loss")
    return y.square().sum() / y.numel()


def auxiliary(probabilities, alpha=0.01):
    if probabilities.ndim != 2 or probabilities.shape[0] == 0:
        raise ValueError("Auxiliary needs a nonempty [tokens,experts] probability table")
    e = probabilities.shape[1]
    winners = torch.argmax(probabilities, dim=-1)
    fractions = F.one_hot(winners, num_classes=e).to(probabilities.dtype).mean(0)
    means = probabilities.mean(0)
    return alpha * e * (fractions * means).sum(), fractions, means


def auxiliary_logit_gradient(probabilities, alpha=0.01):
    _, fractions, _ = auxiliary(probabilities, alpha)
    s, e = probabilities.shape
    return alpha * e / s * probabilities * (fractions - (probabilities * fractions).sum(-1, keepdim=True))
