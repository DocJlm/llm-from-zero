"""Original CPU float64 NF4/DQ teaching format, not bitsandbytes serialization."""
import math
import torch

DTYPE = torch.float64

def positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")

def finite_tensor(value):
    t = torch.as_tensor(value, dtype=DTYPE, device="cpu")
    if not t.numel() or not bool(torch.isfinite(t).all()):
        raise ValueError("expected nonempty finite values")
    return t

def dynamic_codebook():
    pieces = [torch.tensor([0.0, 1.0], dtype=DTYPE)]
    for i in range(7):
        j = torch.arange(2 ** i, dtype=DTYPE)
        means = 0.1 + 0.9 * (j + 0.5) / (2 ** i)
        values = 10.0 ** (i - 6) * means
        pieces += [values, -values]
    return torch.sort(torch.cat(pieces)).values

def encode_blocks(values, table, blocksize):
    positive_integer(blocksize, "blocksize")
    values = finite_tensor(values).reshape(-1)
    table = finite_tensor(table).reshape(-1)
    if not bool((table[1:] > table[:-1]).all()):
        raise ValueError("codebook must be strictly increasing")
    indices, scales = [], []
    for block in values.split(blocksize):
        scale = block.abs().max()
        normalized = block / scale if scale.item() else torch.zeros_like(block)
        index = (normalized[:, None] - table[None, :]).abs().argmin(dim=1)
        scales.append(scale); indices.append(index)
    return torch.cat(indices), torch.stack(scales)

def decode_blocks(codes, scales, table, blocksize):
    positive_integer(blocksize, "blocksize")
    if isinstance(codes, torch.Tensor):
        if codes.dtype not in (torch.int64, torch.int32, torch.uint8):
            raise ValueError("codes must be integers")
        c = codes.to(dtype=torch.int64, device="cpu").reshape(-1)
    else:
        if not codes or any(type(x) is not int for x in codes):
            raise ValueError("codes must be nonempty integers")
        c = torch.tensor(codes, dtype=torch.int64)
    s, t = finite_tensor(scales).reshape(-1), finite_tensor(table).reshape(-1)
    if not c.numel() or s.numel() != math.ceil(c.numel() / blocksize):
        raise ValueError("scale count does not match codes/blocksize")
    if bool((c < 0).any()) or bool((c >= t.numel()).any()):
        raise ValueError("code index outside codebook")
    return t[c] * s[torch.arange(c.numel()) // blocksize]

def pack(codes):
    if any(type(c) is not int or not 0 <= c <= 15 for c in codes) or not codes:
        raise ValueError("NF4 codes must be integers in [0,15]")
    padded = codes + ([7] if len(codes) % 2 else [])
    return [(padded[i] << 4) | padded[i + 1] for i in range(0, len(padded), 2)]

def unpack(payload, count):
    positive_integer(count, "count")
    if len(payload) != (count + 1) // 2 or any(type(c) is not int or not 0 <= c <= 255 for c in payload):
        raise ValueError("packed bytes/count mismatch")
    if count % 2 and payload[-1] % 16 != 7:
        raise ValueError("odd tail must use padding code 7")
    return [n for b in payload for n in (b >> 4, b & 15)][:count]

def quantize(value, table, blocksize=64, double=False, second_blocksize=256):
    t = finite_tensor(value)
    if len(table) != 16 or table[7] != 0:
        raise ValueError("expected the 16-entry NF4 table with zero at index 7")
    codes, scales = encode_blocks(t, table, blocksize)
    record = {"format": "lab53-nf4-v1", "shape": list(t.shape), "count": t.numel(), "blocksize": blocksize,
              "codebook": list(table), "packed": pack(codes.tolist()), "double_quantized": bool(double)}
    if double:
        positive_integer(second_blocksize, "second_blocksize")
        offset = scales.mean()
        dynamic = dynamic_codebook()
        c2, s2 = encode_blocks(scales - offset, dynamic, second_blocksize)
        record["scale_state"] = {"offset": offset.item(), "codes": c2.tolist(), "scales": s2.tolist(),
                                 "blocksize": second_blocksize, "codebook": dynamic.tolist()}
    else:
        record["scales"] = scales.tolist()
    return record

def restored_scales(record):
    if record["double_quantized"]:
        state = record["scale_state"]
        if not math.isfinite(state["offset"]):
            raise ValueError("nonfinite scale offset")
        return decode_blocks(state["codes"], state["scales"], state["codebook"], state["blocksize"]) + state["offset"]
    return finite_tensor(record["scales"])

def dequantize(record):
    required = {"shape", "count", "blocksize", "codebook", "packed", "double_quantized"}
    if record.get("format") != "lab53-nf4-v1" or not required.issubset(record):
        raise ValueError("missing/unsupported format or shape")
    if type(record["double_quantized"]) is not bool:
        raise ValueError("double_quantized must be boolean")
    if record["double_quantized"]:
        if "scale_state" not in record or not {"offset", "codes", "scales", "blocksize", "codebook"}.issubset(record["scale_state"]):
            raise ValueError("incomplete double-quantization scale state")
        if bool((finite_tensor(record["scale_state"]["scales"]) < 0).any()):
            raise ValueError("second-level absmax scales must be nonnegative")
    elif "scales" not in record or bool((finite_tensor(record["scales"]) < 0).any()):
        raise ValueError("missing or negative absmax scales")
    if len(record["codebook"]) != 16 or record["codebook"][7] != 0:
        raise ValueError("invalid NF4 codebook")
    shape = record["shape"]
    if not shape or any(type(n) is not int or n <= 0 for n in shape) or math.prod(shape) != record["count"]:
        raise ValueError("shape/count mismatch")
    codes = unpack(record["packed"], record["count"])
    return decode_blocks(codes, restored_scales(record), record["codebook"], record["blocksize"]).reshape(shape)

def error_decomposition(original, nf4, dq):
    a, b, c = (finite_tensor(x).reshape(-1) for x in (original, nf4, dq))
    if a.shape != b.shape or a.shape != c.shape:
        raise ValueError("error decomposition shape mismatch")
    e1, e2 = b - a, c - b
    first, scale = e1.square().mean(), e2.square().mean()
    cross = 2 * (e1 * e2).mean()
    total = (c - a).square().mean()
    return {"nf4_mse": first.item(), "scale_mse": scale.item(), "cross_term": cross.item(),
            "total_mse": total.item(), "identity_residual": (total - first - scale - cross).item(),
            "max_abs_nf4": e1.abs().max().item(), "max_abs_total": (c - a).abs().max().item()}
