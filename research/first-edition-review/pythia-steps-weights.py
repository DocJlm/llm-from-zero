"""Check pinned local Hub responses and safetensors. No pickle loading, network or training."""
from pathlib import Path
import hashlib
import json
import sys

import torch
from safetensors import safe_open

WORK = Path(".references/pythia-steps-20261209")
CACHE = Path(".references/starter-pythia-replay/hub/models--EleutherAI--pythia-70m/snapshots")
REFERENCE = Path("labs/03-checkpoint-observer/results/reference-cpu.json")
HERE = Path(__file__).parent


def sha(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def identify():
    receipts = read(WORK/"records.json") + read(WORK/"main-record.json")
    records = {}
    for receipt in receipts:
        key = receipt["key"]
        path = WORK / (key+".json")
        assert sha(path) == receipt["sha256"]
        records[key] = read(path)
    refs = {b["name"]:b["targetCommit"] for b in records.pop("refs")["branches"]}
    steps = [0] + [2**i for i in range(10)] + list(range(1000,143001,1000))
    assert set(refs) == {"main"} | {"step"+str(n) for n in steps}
    ledger, files = {}, {}
    for key, metadata in records.items():
        branch = key if key=="main" else "step"+key
        rev = refs[branch]
        assert rev == metadata["sha"]
        files[key] = WORK/"main.safetensors" if key=="main" else CACHE/rev/"model.safetensors"
        fileset = {x["rfilename"]:x for x in metadata["siblings"]}
        weights = fileset["model.safetensors"]
        assert weights["size"] == files[key].stat().st_size
        assert weights["lfs"]["sha256"] == sha(files[key])
        ledger[branch] = dict(revision=rev, size=weights["size"], sha256=weights["lfs"]["sha256"],
            config_blob=fileset["config.json"]["blobId"], tokenizer_blob=fileset["tokenizer.json"]["blobId"],
            api_summary=metadata.get("safetensors"), license_tags=[t for t in metadata["tags"] if t.startswith("license:")])
    for c in read(REFERENCE)["checkpoints"]:
        assert c["revision"] == refs["step"+str(c["step"])]
    for field in ["config_blob","tokenizer_blob"]:
        assert ledger["step143000"][field] == ledger["main"][field]
    return files, dict(requests=receipts, steps=steps, branches=len(refs), checked=ledger)


def compare(files):
    with safe_open(str(files["143000"]), framework="pt", device="cpu") as step, \
         safe_open(str(files["main"]), framework="pt", device="cpu") as main:
        shared = sorted(step.keys())
        assert set(shared) <= set(main.keys())
        extra = sorted(set(main.keys())-set(shared))
        counts, different, downcast, largest = 0, 0, 0, 0.
        different_names = []
        for name in shared:
            x,y = step.get_tensor(name), main.get_tensor(name)
            assert x.shape == y.shape and x.dtype == torch.float32 and y.dtype == torch.float16
            delta = (x-y.float()).abs()
            assert torch.isfinite(delta).all()
            n = int(torch.count_nonzero(delta))
            if n:
                different_names.append(name)
            largest = max(largest, float(delta.max()))
            different += n
            downcast += int(torch.count_nonzero(x.half()!=y))
            counts += x.numel()
        assert counts == 70426624
        additional = {}
        for name in extra:
            tensor = main.get_tensor(name)
            suffix = name.split(".",3)[-1]
            entry = additional.setdefault(suffix,dict(shape=list(tensor.shape),dtype=str(tensor.dtype),copies=0,elements=0,bytes=0))
            assert entry["shape"]==list(tensor.shape) and entry["dtype"]==str(tensor.dtype)
            if suffix=="attention.bias":
                assert torch.equal(tensor,torch.ones_like(tensor).tril())
            entry["copies"] += 1
            entry["elements"] += tensor.numel()
            entry["bytes"] += tensor.numel()*tensor.element_size()
        payloads = {"main":counts*2 + sum(v["bytes"] for v in additional.values()), "143000":counts*4}
        headers = {}
        for key,length in payloads.items():
            with files[key].open("rb") as f:
                headers[key] = 8 + int.from_bytes(f.read(8),"little")
            assert length + headers[key] == files[key].stat().st_size
        return dict(common_tensors=len(shared),common_elements=counts,extra_tensors=len(extra),extra=additional,
            unequal_after_main_to_f32=different,differing_names=different_names,max_abs=largest,
            unequal_after_step_to_f16=downcast,header_including_length=headers,payload=payloads)


if __name__ == "__main__":
    assert not sys.flags.optimize
    torch.set_num_threads(2)
    files, ledger = identify()
    output = compare(files)
    print(output)
    Path(__file__).with_suffix(".json").write_bytes(
        (json.dumps(dict(**ledger,comparison=output,torch=str(torch.__version__)),indent=2)+"\n").encode())
