"""Original packed-document parallel and teacher-input MTP mechanisms."""
import math
import torch
import torch.nn.functional as F
from common import DTYPE, gradients


def make_parameters(config, mode):
    if mode not in {"parallel", "sequential"}:
        raise ValueError("mode must be parallel or sequential")
    c = config["mtp"]
    d, m, v = c["dimension"], c["ffn_width"], len(c["vocabulary"])
    generator = torch.Generator(device="cpu").manual_seed(config["seed"])
    p = {}

    def matrix(name, shape):
        p[name] = (torch.randn(shape, generator=generator, dtype=DTYPE) * c["matrix_std"]).requires_grad_(True)

    def gain(name):
        p[name] = (1 + torch.randn(d, generator=generator, dtype=DTYPE) * c["gain_std"]).requires_grad_(True)

    def block(prefix):
        for suffix in ("q", "k", "v", "o"):
            matrix(prefix + "." + suffix, (d, d))
        matrix(prefix + ".w1", (d, m))
        matrix(prefix + ".w2", (m, d))
        gain(prefix + ".gain1")
        gain(prefix + ".gain2")

    matrix("embedding", (v, d))
    block("trunk")
    matrix("unembedding", (d, v))
    for index in range(c["prediction_heads"] if mode == "parallel" else c["prediction_heads"] - 1):
        if mode == "parallel":
            block(f"head{index}")
        else:
            prefix = f"depth{index + 1}"
            gain(prefix + ".gain_previous")
            gain(prefix + ".gain_token")
            matrix(prefix + ".projection", (2 * d, d))
            block(prefix + ".block")
    return p


def inputs(config):
    c = config["mtp"]
    return torch.tensor(c["tokens"], dtype=torch.long), torch.tensor(c["documents"], dtype=torch.long)


def validate_inputs(tokens, documents, vocab):
    if tokens.ndim != 2 or tokens.shape != documents.shape or tokens.shape[0] == 0 or tokens.shape[1] == 0:
        raise ValueError("tokens and documents must be nonempty [B,T] arrays")
    if tokens.dtype != torch.long or documents.dtype != torch.long:
        raise ValueError("tokens and documents must have dtype int64")
    if (tokens < 0).any() or (tokens >= vocab).any() or (documents < -1).any():
        raise ValueError("Token ID or document ID outside declared range")
    if not torch.equal(tokens == 0, documents == -1):
        raise ValueError("PAD id0 and document id-1 must match exactly")
    for row in documents.tolist():
        previous = -1
        seen = set()
        for identity in row:
            if identity != previous and identity >= 0:
                if identity in seen:
                    raise ValueError("A document must occupy one continuous interval in each row")
                seen.add(identity)
            previous = identity


def prefix_valid(documents, offset):
    """Whether positions t..t+offset are valid and in the same continuous document."""
    b, t = documents.shape
    result = documents >= 0
    for step in range(1, offset + 1):
        same = torch.zeros((b, t), dtype=torch.bool)
        if step < t:
            same[:, :-step] = documents[:, :-step] == documents[:, step:]
        result = result & same
    return result


def positions(documents, dimension, scale):
    rows = []
    for row in documents.tolist():
        last, local = -1, -1
        values = []
        for identity in row:
            local = local + 1 if identity >= 0 and identity == last else 0
            values.append([(local + 1) * (channel + 1) * scale if identity >= 0 else 0.0 for channel in range(dimension)])
            last = identity
        rows.append(values)
    return torch.tensor(rows, dtype=DTYPE)


def attention_mask(documents, active):
    t = documents.shape[1]
    causal = torch.arange(t)[None, :] <= torch.arange(t)[:, None]
    same_document = documents[:, :, None] == documents[:, None, :]
    allowed = same_document & causal & active[:, :, None] & active[:, None, :]
    # Dummy queries have a finite self-only row, then their output is forced to zero.
    allowed = allowed | ((~active)[:, :, None] & torch.eye(t, dtype=torch.bool)[None])
    return allowed


def rms(x, gain, epsilon):
    return x * torch.rsqrt(x.square().mean(dim=-1, keepdim=True) + epsilon) * gain


def block(p, prefix, x, documents, active, config):
    c = config["mtp"]
    b, t, d = x.shape
    heads = c["attention_heads"]
    if d % heads:
        raise ValueError("dimension must be divisible by attention_heads")
    dh = d // heads
    norm = rms(x, p[prefix + ".gain1"], c["epsilon"])
    q, k, v = [(norm @ p[prefix + "." + name]).reshape(b, t, heads, dh).transpose(1, 2) for name in ("q", "k", "v")]
    score = q @ k.transpose(-1, -2) / math.sqrt(dh)
    score = score.masked_fill(~attention_mask(documents, active)[:, None], -torch.inf)
    weights = torch.softmax(score, dim=-1)
    value = (weights @ v).transpose(1, 2).reshape(b, t, d)
    x = x + value @ p[prefix + ".o"]
    norm = rms(x, p[prefix + ".gain2"], c["epsilon"])
    x = x + F.gelu(norm @ p[prefix + ".w1"], approximate="none") @ p[prefix + ".w2"]
    return x * active[..., None]


def shared(p, tokens, documents, config, embedded=None):
    validate_inputs(tokens, documents, p["embedding"].shape[0])
    if embedded is None:
        embedded = p["embedding"][tokens]
    if embedded.shape != (*tokens.shape, config["mtp"]["dimension"]):
        raise ValueError("embedded must have shape[B,T,d]")
    if embedded.dtype != DTYPE or embedded.device.type != "cpu" or not torch.isfinite(embedded).all():
        raise ValueError("embedded must be finite CPU float64")
    active = documents >= 0
    x = (embedded + positions(documents, embedded.shape[-1], config["mtp"]["position_scale"])) * active[..., None]
    return block(p, "trunk", x, documents, active, config), embedded


def forward(p, tokens, documents, config, mode, embedded=None):
    h, embedded = shared(p, tokens, documents, config, embedded)
    count = config["mtp"]["prediction_heads"]
    outputs = []
    if mode == "parallel":
        for index in range(count):
            value = block(p, f"head{index}", h, documents, documents >= 0, config)
            outputs.append(value @ p["unembedding"])
    elif mode == "sequential":
        outputs.append(h @ p["unembedding"])
        t = tokens.shape[1]
        for depth in range(1, count):
            prefix = f"depth{depth}"
            active = prefix_valid(documents, depth)
            indices = (torch.arange(t) + depth).clamp(max=t - 1)
            teacher = embedded[:, indices] * active[..., None]
            joined = torch.cat((rms(h, p[prefix + ".gain_previous"], config["mtp"]["epsilon"]),
                                rms(teacher, p[prefix + ".gain_token"], config["mtp"]["epsilon"])), dim=-1)
            h = block(p, prefix + ".block", joined @ p[prefix + ".projection"], documents, active, config)
            outputs.append(h @ p["unembedding"])
    else:
        raise ValueError("mode must be parallel or sequential")
    return torch.stack(outputs, dim=2)


def label_table(tokens, documents, count):
    b, t = tokens.shape
    labels = torch.full((b, t, count), -100, dtype=torch.long)
    masks = []
    for offset in range(1, count + 1):
        valid = prefix_valid(documents, offset)
        shifted = torch.zeros_like(tokens)
        if offset < t:
            shifted[:, :-offset] = tokens[:, offset:]
        labels[:, :, offset - 1] = torch.where(valid, shifted, -100)
        masks.append(valid)
    return labels, torch.stack(masks, dim=2)


def loss_components(logits, tokens, documents):
    labels, mask = label_table(tokens, documents, logits.shape[2])
    sums, counts = [], []
    for index in range(logits.shape[2]):
        valid = mask[:, :, index]
        n = int(valid.sum())
        counts.append(n)
        sums.append(F.cross_entropy(logits[:, :, index][valid], labels[:, :, index][valid], reduction="sum") if n else logits[:, :, index].sum() * 0)
    return sums, counts, labels, mask


def combine_loss(sums, counts, auxiliary_weight=0.2, global_counts=None):
    denom = counts if global_counts is None else global_counts
    if len(sums) != len(denom) or not denom or denom[0] <= 0:
        raise ValueError("At least one main effective target is required, with one count per head")
    if not math.isfinite(auxiliary_weight) or auxiliary_weight < 0:
        raise ValueError("auxiliary_weight must be finite and nonnegative")
    extra = len(sums) - 1
    contributions = []
    for index, (total, n) in enumerate(zip(sums, denom)):
        coefficient = 1.0 if index == 0 else auxiliary_weight / extra
        contributions.append(total * coefficient / n if n else total * 0)
    return sum(contributions), contributions


def forward_by_documents(p, tokens, documents, config, mode):
    """Independent slicing path: no packed attention mask is needed between documents."""
    b, t = tokens.shape
    pieces = {}
    for row in range(b):
        start = 0
        while start < t:
            if documents[row, start] < 0:
                start += 1
                continue
            end = start + 1
            while end < t and documents[row, end] == documents[row, start]:
                end += 1
            part = forward(p, tokens[row:row + 1, start:end], documents[row:row + 1, start:end], config, mode)[0]
            for offset in range(end - start):
                pieces[(row, start + offset)] = part[offset]
            start = end
    zero = torch.zeros((config["mtp"]["prediction_heads"], p["unembedding"].shape[1]), dtype=DTYPE)
    return torch.stack([torch.stack([pieces.get((row, position), zero) for position in range(t)]) for row in range(b)])


def parallel_serial_gradients(p, tokens, documents, config, clear_shared=False):
    """Figure2-style boundary accumulation; optional deliberately wrong output clearing."""
    for value in p.values():
        value.grad = None
    h, _ = shared(p, tokens, documents, config)
    boundary = h.detach().requires_grad_(True)
    labels, mask = label_table(tokens, documents, config["mtp"]["prediction_heads"])
    counts = [int(mask[:, :, k].sum()) for k in range(mask.shape[2])]
    total_value = 0.0
    for index in range(mask.shape[2]):
        if clear_shared:
            p["unembedding"].grad = None
        z = block(p, f"head{index}", boundary, documents, documents >= 0, config) @ p["unembedding"]
        valid = mask[:, :, index]
        loss_sum = F.cross_entropy(z[valid], labels[:, :, index][valid], reduction="sum") if counts[index] else z.sum() * 0
        coefficient = 1.0 if index == 0 else config["mtp"]["lambda"] / (mask.shape[2] - 1)
        loss = loss_sum * coefficient / counts[index] if counts[index] else loss_sum * 0
        total_value += float(loss.detach())
        loss.backward()
    h.backward(boundary.grad)
    return total_value, {k: torch.zeros_like(v) if v.grad is None else v.grad.clone() for k, v in p.items()}


def per_head_gradient_sum(p, logits, tokens, documents, config):
    sums, counts, _, _ = loss_components(logits, tokens, documents)
    _, terms = combine_loss(sums, counts, config["mtp"]["lambda"])
    result = {key: torch.zeros_like(value) for key, value in p.items()}
    for term in terms:
        current = gradients(term, p, retain_graph=True)
        for key in result:
            result[key] = result[key] + current[key]
    return result
