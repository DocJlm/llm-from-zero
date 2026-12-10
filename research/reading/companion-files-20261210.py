"""Recheck the pinned homework attachments without importing upstream Python."""
from collections import Counter
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import pickle
import pickletools
import struct
import tomllib

from PIL import Image
import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
ROOT = RESEARCH.parent
STEM = Path(__file__).stem
LITERAL_OPS = set("""
PROTO FRAME EMPTY_DICT MEMOIZE MARK SHORT_BINUNICODE EMPTY_LIST BININT1 LONG1 BININT
TUPLE2 NEWFALSE BINGET SETITEMS APPENDS BININT2 APPEND LONG_BINGET BINUNICODE BINFLOAT STOP
""".split())


class LiteralReader(pickle.Unpickler):
    def find_class(self, module, name):
        raise ValueError("Class references are outside this fixed snapshot format")


def allocator(raw):
    assert {op.name for op, _, _ in pickletools.genops(raw)} <= LITERAL_OPS
    snapshot = LiteralReader(io.BytesIO(raw)).load()
    segments = snapshot["segments"]
    states = Counter()
    for seg in segments:
        blocks = seg["blocks"]
        assert sum(b["size"] for b in blocks) == seg["total_size"]
        for block in blocks:
            states[block["state"]] += block["size"]
    totals = {k: sum(s[k] for s in segments) for k in
              ("total_size", "allocated_size", "active_size", "requested_size")}
    assert states["active_allocated"] == totals["allocated_size"]
    return dict(segments=len(segments), totals=totals, block_bytes=states,
                traces=[Counter(t["action"] for t in stream) for stream in snapshot["device_traces"]])


def language_dictionary(raw):
    magic, version = struct.unpack_from("<ii", raw)
    size, words, count, tokens, prune_count = struct.unpack_from("<iiiqq", raw, 64)
    assert (magic, version) == (793712314, 12) and size == words + count
    cursor = 64 + struct.calcsize("<iiiqq")
    labels = []
    for index in range(size):
        end = raw.index(0, cursor)
        frequency, kind = struct.unpack_from("<qb", raw, end + 1)
        assert frequency >= 0 and kind == int(index >= words)
        if kind == 1:
            label = raw[cursor:end].decode("ascii")
            assert label.startswith("__label__")
            labels.append(label[9:])
        cursor = end + 10
    assert len(set(labels)) == count == 176 and {"en", "zh"} <= set(labels)
    return dict(version=version, entries=size, words=words, labels=count, tokens=tokens,
                prune_entries=prune_count, dictionary_end=cursor, prediction_run=False)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = Counter()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        self.tags[tag] += 1
        self.targets.extend(v for k, v in attrs if k in {"src", "href"})


def tensor_check(weights, inputs, targets):
    assert inputs.shape == (20, 10) and targets.shape == (20, 5)
    assert all(t.isfinite().all() for t in (inputs, targets, *weights.values()))
    value = torch.zeros(1, 784)
    for name in ("fc1", "fc2", "fc3"):
        value = F.linear(value, weights[name + ".weight"], weights[name + ".bias"])
        if name != "fc3":
            value = F.relu(value)
    log_probs = F.log_softmax(value, dim=1)
    probability_sum = log_probs.exp().sum().item()
    assert log_probs.shape == (1, 10) and abs(probability_sum - 1) < 1e-6

    def gradient(x, y):
        w = torch.zeros(10, 5, dtype=torch.float64, requires_grad=True)
        loss = F.mse_loss(x.double() @ w, y.double())
        return torch.autograd.grad(loss, w)[0]

    full = gradient(inputs, targets)
    def check_split(n):
        left = gradient(inputs[:n], targets[:n])
        right = gradient(inputs[n:], targets[n:])
        weighted = (left * n + right * (20 - n)) / 20
        assert torch.allclose(full, weighted, atol=1e-14, rtol=0)
        return {"row_weighted_max_abs": (weighted - full).abs().max().item(),
                "equal_weight_max_abs": ((left + right) / 2 - full).abs().max().item()}
    even, uneven = check_split(10), check_split(7)
    assert even["equal_weight_max_abs"] < 1e-14 and uneven["equal_weight_max_abs"] > 0.001
    return dict(torch=str(torch.__version__), device="cpu", weight_parameters=sum(t.numel() for t in weights.values()),
                shapes={k: list(v.shape) for k, v in weights.items()}, zero_input_probability_sum=probability_sum,
                inputs=list(inputs.shape), targets=list(targets.shape), halves=even, seven_and_thirteen=uneven,
                distributed_processes_started=0)


def check():
    rows = [json.loads(line) for line in (HERE / (STEM + ".jsonl")).read_bytes().splitlines()]
    assert len(rows) == len({(r["repository"], r["path"]) for r in rows}) == 34
    manifests = {}
    checks, tensors = {}, {}
    for row in rows:
        repo = row["repository"]
        if repo not in manifests:
            manifest = json.loads((RESEARCH / "manifests" / (repo.replace("/", "--") + ".json")).read_bytes())
            manifests[repo] = manifest["commit"], {f["path"]: f for f in manifest["files"]}
        commit, files = manifests[repo]
        rel = row["path"]
        path = ROOT / ".references" / repo / rel
        raw = path.read_bytes()
        oid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        assert commit == row["commit"] and row["blob_sha"] == files[rel]["blob_sha"] == oid
        assert len(raw) == row["bytes"] == files[rel]["bytes"]
        suffix = path.suffix.lower()
        entry = dict(repository=repo, path=rel, blob=oid, bytes=len(raw))
        if suffix in (".png", ".jpg", ".jpeg"):
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                entry["dimensions"] = list(im.size)
                assert f"{im.width}×{im.height}" in row["read_scope"]
        elif suffix == ".pickle":
            entry["allocator"] = allocator(raw)
        elif suffix == ".pt":
            tensors[path.name] = torch.load(io.BytesIO(raw), weights_only=True, map_location="cpu")
        elif suffix == ".ftz":
            entry["dictionary"] = language_dictionary(raw)
        elif suffix == ".lock":
            lock = tomllib.loads(raw.decode())
            names = {"numpy", "torch", "warcio", "fasttext", "triton"}
            entry.update(packages=len(lock["package"]), python=lock["requires-python"],
                         selected=[(p["name"], p["version"]) for p in lock["package"] if p["name"] in names])
        elif path.name == ".gitignore":
            entry["pattern_lines"] = sum(bool(line.strip()) and not line.startswith("#") for line in raw.decode().splitlines())
        elif suffix == ".html":
            parser = Tags()
            parser.feed(raw.decode())
            parser.close()
            assert parser.tags["h1"] == 1 and parser.tags["p"] == 2
            assert {"testlink.html", "test.jpg"} <= set(parser.targets)
            entry.update(tags=parser.tags, targets=parser.targets)
        checks[repo + "/" + rel] = entry
    replay = tensor_check(tensors["mnist_simple_ddp.pt"], tensors["ddp_test_data.pt"], tensors["ddp_test_labels.pt"])
    return dict(files=len(rows), bytes=sum(r["bytes"] for r in rows), checks=list(checks.values()), tensor_replay=replay)


if __name__ == "__main__":
    result = check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    print(result["files"], result["bytes"], result["tensor_replay"])
