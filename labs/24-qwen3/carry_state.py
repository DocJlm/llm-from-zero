"""Reproduce a scalar hand calculation, or load four trained gates for a miniature recurrent-state exercise."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

INPUT = (0, 1, -1, 1, 0)
# key axis, two target values, two query coordinates
STEPS = ((0,(1,2),(1,0)), (1,(-2,1),(1,1)), (0,(0,1),(0,1)),
         (1,(1,0),(1,0)), (0,(-1,2),(1,-1)))


def scalar(values, state=0.0):
    outputs = []
    for value in values:
        old = 0.5 * state
        state = old + 0.5 * (value - old)
        outputs.append(state)
    return outputs


def checked_slice(cache, name, url, start, stop, digest):
    path = cache / name
    count = stop - start
    if path.is_file():
        data = path.read_bytes()
        if len(data) == count and sha256(data).hexdigest() == digest:
            return data
        raise ValueError(f"Cached {path} differs from the frozen input.")
    request = Request(url + f"?range={start}-{stop-1}", headers={
        "Range": f"bytes={start}-{stop-1}", "Accept-Encoding": "identity"})
    with urlopen(request, timeout=60) as response:
        if response.status != 206 or not response.headers.get("Content-Range","").startswith(f"bytes {start}-{stop-1}/"):
            raise ValueError("The server did not return the requested byte range.")
        data = response.read(count+1)
    if len(data) != count or sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected bytes for {name}.")
    cache.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=cache, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return data


def checkpoint(cache):
    manifest = json.loads(Path(__file__).with_name("frozen-gates.json").read_bytes())
    info = manifest["shard_header"]
    url = f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{info['shard']}"
    header = checked_slice(cache,"shard.header",url,0,info["bytes"],info["sha256"])
    if struct.unpack("<Q",header[:8])[0] != len(header)-8:
        raise ValueError("Invalid safetensors header length.")
    metadata = json.loads(header[8:])
    weights = {}
    for name, expected in manifest["tensors"].items():
        record = metadata[manifest["prefix"]+name]
        if any(record[k] != expected[k] for k in ("dtype","shape","data_offsets")):
            raise ValueError(f"Unexpected tensor descriptor for {name}.")
        start, stop = record["data_offsets"]
        raw = checked_slice(cache,name+".bin",url,len(header)+start,len(header)+stop,expected["sha256"])
        if record["dtype"] == "F32":
            numbers = [v for v, in struct.iter_unpack("<f",raw)]
        elif record["dtype"] == "BF16":
            numbers = [struct.unpack("<f",b"\x00\x00"+pair)[0] for pair, in struct.iter_unpack("<2s",raw)]
        else:
            raise ValueError(record["dtype"])
        # The five teaching inputs have only coordinate zero nonzero.
        stride = record["shape"][-1] if len(record["shape"]) == 2 else 1
        weights[name] = numbers[::stride]
    return weights


def run_head(head, weights, begin, end, initial=None):
    state = [[0.0,0.0],[0.0,0.0]] if initial is None else [row[:] for row in initial]
    outputs = []
    for step in range(begin,end):
        x = INPUT[step]
        a = x*weights["in_proj_a.weight"][head] + weights["dt_bias"][head]
        softplus = max(a,0) + math.log1p(math.exp(-abs(a)))
        decay = math.exp(-math.exp(weights["A_log"][head])*softplus)
        mix = 1/(1+math.exp(-x*weights["in_proj_b.weight"][head]))
        axis, target, query = STEPS[step]
        state = [[decay*v for v in row] for row in state]
        state[axis] = [v+mix*(y-v) for v,y in zip(state[axis],target)]
        outputs.append([(query[0]*a+query[1]*b)/math.sqrt(2) for a,b in zip(*state)])
    return outputs,state


def trained(weights):
    errors = [0.0]*4
    for head in range(16):
        full, final = run_head(head,weights,0,5)
        for split in range(1,5):
            prefix, carry = run_head(head,weights,0,split)
            suffix, end = run_head(head,weights,split,5,carry)
            if prefix+suffix != full or end != final:
                raise ArithmeticError("Continuation differs from a single run.")
            reset,_ = run_head(head,weights,split,5)
            errors[split-1] = max(errors[split-1],max(abs(a-b) for row,other in zip(reset,suffix) for a,b in zip(row,other)))
    return dict(heads=16, exact_splits=[1,2,3,4], reset_max_error=errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trained", action="store_true", help="Use actual layer-zero gate tensors from Qwen3.5-0.8B.")
    parser.add_argument("--cache", type=Path, default=Path(".references/qwen-reader-gates"))
    args = parser.parse_args()
    values = (4,0,2)
    result = dict(hand=scalar(values), carried=scalar(values[2:],scalar(values[:2])[-1]), reset=scalar(values[2:]))
    if args.trained:
        result["trained"] = trained(checkpoint(args.cache))
    print(json.dumps(result,indent=2))
