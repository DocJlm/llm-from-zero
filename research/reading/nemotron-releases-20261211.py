"""Verify the five fixed BF16 weight maps and read selected safetensors headers without fetching tensor data."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/nemotron-releases-20261211"
INPUTS = ROOT / "research/manifests/nemotron-releases-20261211.json"

def fetch_range(url, start, end):
    req = Request(url + f"?header-range={start}-{end}", headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"})
    with urlopen(req, timeout=60) as response:
        expected = f"bytes {start}-{end}/"
        if response.status != 206 or not response.headers.get("Content-Range", "").startswith(expected):
            raise ValueError(f"Expected {expected} in shard header response")
        body = response.read(end - start + 2)
    assert len(body) == end - start + 1
    return body

def read_header(info):
    base, shard, cache = info
    path = cache / (shard + ".header")
    if not path.is_file():
        url = base + shard
        prefix = fetch_range(url, 0, 7)
        size, = unpack("<Q", prefix)
        assert 1 <= size <= 16_000_000
        path.write_bytes(prefix + fetch_range(url, 8, size + 7))
    raw = path.read_bytes()
    assert unpack("<Q", raw[:8])[0] == len(raw) - 8
    return shard, (json.loads(raw[8:]), dict(shard=shard, bytes=len(raw), sha256=sha256(raw).hexdigest()))

def review(model):
    key = model["repo"].split("/")[-1]
    folder = CACHE / key
    base = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/"
    folder.mkdir(parents=True, exist_ok=True)
    for item in model["files"]:
        path = folder / item["path"]
        if not path.is_file():
            with urlopen(item["url"], timeout=60) as response:
                data = response.read()
            assert sha256(data).hexdigest() == item["sha256"]
            path.write_bytes(data)
        assert sha256(path.read_bytes()).hexdigest() == item["sha256"]
    cfg = json.loads((folder / "config.json").read_bytes())
    index = json.loads((folder / "model.safetensors.index.json").read_bytes())
    weights = index["weight_map"]
    vl = "llm_config" in cfg
    c = cfg.get("llm_config", cfg)
    prefix = ("language_model." if vl else "") + "backbone.layers."
    types = c.get("layers_block_type")
    if types is None:
        types = [{"M":"mamba", "*":"attention", "E":"moe"}[s] for s in c["hybrid_override_pattern"]]
    layer_ids = {int(k[len(prefix):].split(".")[0]) for k in weights if k.startswith(prefix)}
    assert layer_ids == set(range(len(types)))
    experts, k = c["n_routed_experts"], c["num_experts_per_tok"]
    latent = c.get("moe_latent_size")
    routed_names = [name for name in weights if name.startswith(prefix) and ".mixer.experts." in name]
    assert len(routed_names) == types.count("moe") * experts * 2
    for i, block in enumerate(types):
        start = f"{prefix}{i}.mixer."
        markers = {"mamba":"A_log", "attention":"q_proj.weight", "moe":"gate.weight"}
        assert [t for t, n in markers.items() if start+n in weights] == [block]
        if block == "moe":
            for e in range(experts):
                assert all(start+f"experts.{e}.{proj}_proj.weight" in weights for proj in ("up", "down"))
            for name in ("fc1_latent_proj", "fc2_latent_proj"):
                assert (start+name+".weight" in weights) == bool(latent)
    first = prefix + str(types.index("moe")) + ".mixer."
    d, h, hs = c["hidden_size"], c["moe_intermediate_size"], c["moe_shared_expert_intermediate_size"]
    l = latent or d
    shapes = {"gate.weight":[experts,d], "experts.0.up_proj.weight":[h,l], "experts.0.down_proj.weight":[l,h],
              "shared_experts.up_proj.weight":[hs,d], "shared_experts.down_proj.weight":[d,hs]}
    if latent:
        shapes.update({"fc1_latent_proj.weight":[l,d], "fc2_latent_proj.weight":[d,l]})
    shards = sorted({weights[first+name] for name in shapes})
    with ThreadPoolExecutor(max_workers=3) as pool:
        headers = dict(pool.map(read_header, [(base, s, folder) for s in shards]))
    tensors = {}
    for name, shape in shapes.items():
        shard = weights[first+name]
        record = headers[shard][0][first+name]
        assert record["shape"] == shape and record["dtype"] == "BF16", (key, name, record, shape)
        assert record["data_offsets"][1]-record["data_offsets"][0] == 2*shape[0]*shape[1]
        tensors[name] = dict(shard=shard, **record)
    return dict(repo=model["repo"],revision=model["revision"],language_layers=len(types),counts=dict(Counter(types)),
                attention_at=[i for i,t in enumerate(types) if t=="attention"],hidden=d,latent=latent,experts=experts,
                selected=k,intermediate=h,shared_intermediate=hs,kv_heads=c["num_key_value_heads"],head_dim=c["head_dim"],
                kv_bytes_per_position=types.count("attention")*2*c["num_key_value_heads"]*c["head_dim"]*2,
                modules=dict(Counter(name.split(".")[0] for name in weights)),shards=len(set(weights.values())),
                weight_index_metadata=index["metadata"],tensor_prefix=first,tensors=tensors,headers=[headers[s][1] for s in shards])

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write the report instead of verifying the recorded bytes.")
    args = parser.parse_args()
    manifest = json.loads(INPUTS.read_bytes())
    rows = [review(model) for model in manifest["models"]]
    for row in rows:
        print(row["repo"],row["counts"],len(row["headers"]),flush=True)
    out = dict(models=rows,scope="Weights indexed by name. Shape and dtype from selected physical headers in the first MoE layer. No weight values or model execution.")
    report = Path(__file__).with_suffix(".json")
    data = (json.dumps(out,indent=2)+"\n").encode()
    if args.write:
        report.write_bytes(data)
    else:
        assert report.read_bytes() == data, "The five release records differ from the frozen report."
