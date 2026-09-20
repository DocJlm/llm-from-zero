"""Fixed-trajectory OLMoRL surrogate mechanisms, not an RL training system."""
from __future__ import annotations
import hashlib
import json
import math
import torch


def finite_positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


def advantages(rewards):
    if rewards.ndim != 1 or rewards.numel() < 2 or not torch.isfinite(rewards).all():
        raise ValueError("one finite reward vector per group, with at least two responses")
    # The reward is an observation, not a differentiable model output here.
    rewards = rewards.detach()
    return rewards - rewards.mean()


def surrogate(logits, old, rollout, advantage, mask, *, cap=2., lower=.2, higher=.272,
              mode="correct"):
    """All arrays [responses, time]; logits parameterize selected vs other token.

    Old distributions and advantages are fixed observations. Mask selects targets;
    all supplied values, including padding placeholders, must be finite and valid.
    Returns negative objective for minimization and unreduced diagnostic arrays.
    """
    if logits.ndim != 2 or logits.numel() == 0 or logits.dtype != torch.float64 or logits.device.type != "cpu":
        raise ValueError("logits must be a nonempty CPU float64 [responses,time] tensor")
    for name, value in (("old", old), ("rollout", rollout), ("advantage", advantage)):
        if value.shape != logits.shape or value.dtype != logits.dtype or value.device != logits.device:
            raise ValueError(f"{name} must have the same shape, dtype and device as logits")
        if not torch.isfinite(value).all():
            raise ValueError(f"{name} must be finite")
    if mask.shape != logits.shape or mask.dtype != torch.bool or mask.device != logits.device:
        raise ValueError("mask must be bool with the same shape and device")
    if not torch.isfinite(logits).all() or not mask.any():
        raise ValueError("finite logits and at least one valid target required")
    if ((old <= 0) | (old >= 1) | (rollout <= 0) | (rollout >= 1)).any():
        raise ValueError("old and rollout probabilities must be strictly between zero and one")
    finite_positive(cap, "cap")
    if not isinstance(lower, (int, float)) or isinstance(lower, bool) or not math.isfinite(lower) or not 0 < lower < 1:
        raise ValueError("lower must be in (0,1)")
    finite_positive(higher, "higher")
    if mode not in {"correct", "collapsed_ratio", "uncapped_old_ratio"}:
        raise ValueError("unknown comparison mode")
    old, rollout, advantage = old.detach(), rollout.detach(), advantage.detach()
    probability = torch.sigmoid(logits)
    ratio = probability / (rollout if mode == "collapsed_ratio" else old)
    correction = old / rollout
    if mode == "collapsed_ratio":
        correction = torch.ones_like(correction)
    elif mode == "correct":
        correction = correction.clamp(max=cap)
    clipped = ratio.clamp(min=1-lower, max=1+higher)
    objective = correction * torch.minimum(ratio*advantage, clipped*advantage)
    if not torch.isfinite(objective).all():
        raise ValueError("surrogate overflow; reduce the probability-ratio range")
    numerator = -objective[mask].sum()
    return numerator / mask.sum(), {
        "probability": probability, "update_ratio": ratio,
        "old_engine_correction": correction, "clipped_ratio": clipped,
        "token_objective": objective, "negative_sum": numerator,
        "valid_targets": int(mask.sum()),
    }


def fixture(config):
    lengths = config["lengths"]
    if len(lengths) < 2 or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in lengths):
        raise ValueError("positive integer lengths required")
    count, width = len(lengths), max(lengths)
    def rows(name):
        values = config[name]
        if len(values) != count or any(isinstance(v, bool) or not isinstance(v, (int, float)) or
            not math.isfinite(v) or not 0 < v < 1 for v in values):
            raise ValueError(f"{name}: one probability strictly in (0,1) per response")
        return torch.tensor(values, dtype=torch.float64)[:, None].expand(count, width).clone()
    current = rows("current_probabilities")
    logits = torch.log(current/(1-current)).requires_grad_()
    old, rollout = rows("old_training_probabilities"), rows("rollout_probabilities")
    rewards = torch.tensor(config["rewards"], dtype=torch.float64)
    if rewards.shape != (count,):
        raise ValueError("reward count must equal response count")
    advantage = advantages(rewards)[:, None].expand(count, width).clone()
    mask = torch.arange(width)[None, :] < torch.tensor(lengths)[:, None]
    return logits, old, rollout, advantage, mask


class FixedQueue:
    """Synchronous finite candidate queue. There is no RNG, actor or prefetch."""
    def __init__(self, groups, batch_groups=2, state=None):
        if isinstance(batch_groups, bool) or not isinstance(batch_groups, int) or batch_groups < 1:
            raise ValueError("batch_groups must be a positive integer")
        self.groups = json.loads(json.dumps(groups, allow_nan=False))
        if not isinstance(self.groups, list):
            raise ValueError("groups must be a list")
        ids = set()
        for group in self.groups:
            if set(group) != {"id", "rewards"} or not isinstance(group["id"], str) or not group["id"] or group["id"] in ids:
                raise ValueError("unique nonempty group IDs required")
            ids.add(group["id"])
            r = group["rewards"]
            if not isinstance(r, list) or len(r) < 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in r):
                raise ValueError("finite reward lists with at least two entries required")
        self.batch_groups = batch_groups
        encoded = json.dumps({"groups": self.groups, "batch_groups": batch_groups}, sort_keys=True, allow_nan=False)
        self.identity = hashlib.sha256(encoded.encode()).hexdigest()
        self.cursor, self.pending = 0, []
        if state is not None:
            if set(state) != {"identity", "cursor", "pending"} or state["identity"] != self.identity:
                raise ValueError("queue state identity mismatch")
            cursor = state["cursor"]
            if isinstance(cursor, bool) or not isinstance(cursor, int) or not 0 <= cursor <= len(self.groups):
                raise ValueError("invalid queue cursor")
            if not isinstance(state["pending"], list) or any(isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < cursor for i in state["pending"]):
                raise ValueError("pending must contain consumed integer indices")
            # This tiny fixed queue can replay the prefix to validate pending state.
            for _ in range(cursor):
                self.advance()
            if state["pending"] != self.pending:
                raise ValueError("pending groups do not match the consumed prefix")

    def snapshot(self):
        return {"identity": self.identity, "cursor": self.cursor, "pending": list(self.pending)}

    def advance(self):
        if self.cursor == len(self.groups):
            return None
        index = self.cursor
        group = self.groups[index]
        self.cursor += 1
        signal = min(group["rewards"]) != max(group["rewards"])
        if signal:
            self.pending.append(index)
        batch = []
        if len(self.pending) == self.batch_groups:
            batch = [self.groups[i]["id"] for i in self.pending]
            self.pending = []
        return {"candidate_index": index, "id": group["id"], "has_signal": signal, "emitted_batch": batch}

    def finish(self):
        if self.cursor != len(self.groups):
            raise ValueError("queue has unconsumed candidates")
        # Do not silently update on a smaller-than-requested final batch.
        return {"pending_ids": [self.groups[i]["id"] for i in self.pending],
                "action": "skip_incomplete" if self.pending else "complete"}
