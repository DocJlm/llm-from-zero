"""Shared arithmetic for the public single/DDP entry: one shift and one global denominator."""
from contextlib import nullcontext
import copy
import torch
from torch.nn import functional as F
from task_v1 import require


def collate(examples, device="cpu", pad_id=151643):
    require(type(examples) is list and len(examples) > 0, "nonempty batch")
    length = max(len(r["input_ids"]) for r in examples)
    x = torch.full((len(examples), length), pad_id, dtype=torch.long, device=device)
    labels = torch.full_like(x, -100)
    attention = torch.zeros_like(x)
    for i, row in enumerate(examples):
        n = len(row["input_ids"])
        require(n == len(row["labels"]) and n > 0, "input/label shape")
        require(all(type(v) is int for v in row["input_ids"]+row["labels"]), "integer token IDs")
        x[i, :n] = torch.tensor(row["input_ids"], dtype=torch.long, device=device)
        labels[i, :n] = torch.tensor(row["labels"], dtype=torch.long, device=device)
        attention[i, :n] = 1
    count = int((labels != -100).sum())
    require(count > 0 and count == sum(r["target_tokens"] for r in examples), "effective target count")
    return x, attention, labels, count


def loss_sum(model, examples, device="cpu", pad_id=151643):
    x, attention, labels, count = collate(examples, device, pad_id)
    # No labels argument: the data already performs exactly one causal shift.
    logits = model(input_ids=x, attention_mask=attention, use_cache=False).logits
    require(logits.shape[:2] == labels.shape, "logits/labels alignment")
    loss = F.cross_entropy(logits.float().reshape(-1, logits.shape[-1]), labels.reshape(-1),
                           reduction="sum", ignore_index=-100)
    require(bool(torch.isfinite(loss)), "nonfinite loss")
    return loss, count


def rank_rows(global_rows, rank, world_size):
    require(world_size in [1, 2, 4, 8] and type(rank) is int and 0 <= rank < world_size, "rank layout")
    require(len(global_rows) == 16, "fixed global sample batch is 16")
    return global_rows[rank::world_size]


def backward_global_update(model, global_rows, rank, world_size, device, pad_id=151643):
    """Accumulate one update. Caller owns zero_grad/clip/optimizer.step."""
    local = rank_rows(global_rows, rank, world_size)
    local_count = sum(row["target_tokens"] for row in local)
    denominator = torch.tensor(local_count, dtype=torch.int64, device=device)
    if world_size > 1:
        require(torch.distributed.is_initialized(), "real collective required for multi-rank entry")
        torch.distributed.all_reduce(denominator, op=torch.distributed.ReduceOp.SUM)
    total = int(denominator)
    require(total == sum(r["target_tokens"] for r in global_rows), "global denominator mismatch")
    local_sum = 0.0
    for index, row in enumerate(local):
        sync = model.no_sync() if world_size > 1 and index != len(local)-1 else nullcontext()
        with sync:
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=str(device).startswith("cuda")):
                loss, _ = loss_sum(model, [row], device, pad_id)
                # DDP averages gradients, so undo that average before global-token normalization.
                scaled = loss*world_size/total
            scaled.backward()
            local_sum += loss.detach().double().item()
    return {"local_nll_sum": local_sum, "local_target_tokens": local_count,
            "global_target_tokens": total, "local_examples": len(local)}


class GlobalOrder:
    def __init__(self, size, seed):
        require(type(size) is int and size > 0 and size % 16 == 0, "global dataset divisible by16")
        self.size = size
        self.generator = torch.Generator(device="cpu").manual_seed(seed+100003)
        self.order, self.cursor, self.epochs = [], 0, 0

    def next(self):
        if self.cursor == len(self.order):
            self.order = torch.randperm(self.size, generator=self.generator).tolist()
            self.cursor = 0
            self.epochs += 1
        result = self.order[self.cursor:self.cursor+16]
        require(len(result) == 16, "complete global batch")
        self.cursor += 16
        return result

    def state(self):
        return {"size": self.size, "order": self.order.copy(), "cursor": self.cursor, "epochs": self.epochs,
                "rng": self.generator.get_state().clone()}

    def restore(self, state):
        require(state["size"] == self.size, "sampler size")
        require(type(state["cursor"]) is int and type(state["epochs"]) is int, "sampler counter types")
        require((state["order"] == [] and state["cursor"] == 0 and state["epochs"] == 0)
                or (state["epochs"] > 0 and all(type(i) is int for i in state["order"])
                    and sorted(state["order"]) == list(range(self.size))
                    and 0 < state["cursor"] <= self.size and state["cursor"] % 16 == 0),
                "sampler permutation or completed-batch cursor")
        self.order = copy.deepcopy(state["order"])
        self.cursor, self.epochs = state["cursor"], state["epochs"]
        self.generator.set_state(state["rng"].clone())
