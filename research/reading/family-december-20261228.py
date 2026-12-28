"""Audit pinned metadata, never fetch weight bodies. Python 3.10+, requests for --fetch."""
import argparse
from collections import Counter
import hashlib
import json
from math import prod
from pathlib import Path
import re
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "research/manifests/family-december-20261228.json"
REPOS = {
  "glm": [
    "zai-org/GLM-5.4",
    "e123c583d8cea643b7fec941d9b4b925a4ca4c2b"
  ],
  "gb": [
    "zai-org/GLM-5.4-BF16",
    "a546af7b525aac32187222e5fcff6a67ed960a08"
  ],
  "gf": [
    "zai-org/GLM-5.4-FP8",
    "8821d1de13c36c09d7eb89c3b5c95dc6d24599cd"
  ],
  "hy": [
    "tencent/Hy4.1-flash",
    "e08355106a4203e212bc512c809912a28d2509ff"
  ],
  "hq": [
    "tencent/Hy4.1-flash-INT4",
    "511b3709fccd1889fbc2f5abb8b957fbdbaf1872"
  ],
  "mg": [
    "meta-models/Muse-Glimmer-1.5-30B",
    "4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa"
  ],
  "ma": [
    "meta-models/Muse-Glimmer-1.5-30B-assistant",
    "f8417c127ef82fd30337acd210ea2a89c9f9f65c"
  ],
  "mi": [
    "meta-models/Muse-Glimmer-1.5-30B-INT4",
    "a40eef960bfbb0afd41ced4ba1fc168f46d968bf"
  ],
  "mn": [
    "meta-models/Muse-Glimmer-1.5-30B-NVFP4",
    "10be8b0abc62ea899ac715f7d9ad29517b203604"
  ]
}
CODE = {
  "configuration_glm_loop.py": [
    "src/transformers/models/glm_loop/configuration_glm_loop.py",
    "c9a275744daae829fea9af9917d3342a50f50fb3",
    "029591253aa90b1244519881e4cf1149ec879b6f"
  ],
  "modeling_glm_loop.py": [
    "src/transformers/models/glm_loop/modeling_glm_loop.py",
    "c9a275744daae829fea9af9917d3342a50f50fb3",
    "3b0e181dc10b0d7baf6d18521242f4f80a8de432"
  ],
  "configuration_hy_v4_flash.py": [
    "src/transformers/models/hy_v4_flash/configuration_hy_v4_flash.py",
    "b83ebd84f19ccf54590b5d422af8641bfee46109",
    "7a449ded9b799dcf63e616744421a7fa52aa1945"
  ],
  "modeling_hy_v4_flash.py": [
    "src/transformers/models/hy_v4_flash/modeling_hy_v4_flash.py",
    "b83ebd84f19ccf54590b5d422af8641bfee46109",
    "bf3ddaa57e47a5a67b16ded9ee59d17a766dc6c6"
  ]
}
WIDTHS = {"BF16": 2, "F16": 2, "F32": 4, "U8": 1, "I8": 1, "F8_E4M3": 1}
INDEX = "model.safetensors.index.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(url, span=None):
    import requests
    headers = {"Accept-Encoding": "identity"}
    if span:
        start, end, full = span
        limit = end - start + 1
        headers["Range"] = f"bytes={start}-{end}"
    else:
        limit = 16_000_000
    with requests.get(url, headers=headers, timeout=35, stream=True) as r:
        r.raise_for_status()
        if span:
            require(r.status_code == 206 and
                    r.headers.get("Content-Range") == f"bytes {start}-{end}/{full}", url)
        data = r.raw.read(limit + 1)
        require(len(data) == limit if span else 0 < len(data) <= limit, url)
        return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(data, info):
    require(len(data) == info.get("size", len(data)), "file length")
    if info.get("lfs"):
        require(digest(data) == info["lfs"]["sha256"], "LFS oid")
    else:
        header = f"blob {len(data)}\0".encode()
        require(hashlib.sha1(header + data).hexdigest() == info["blobId"], "Git blob")
    return digest(data)


def selected(key, names, mapping):
    if key.startswith("g"):
        return {shard for name, shard in mapping.items() if name.startswith("loop_region_gate_")
                or name in ("model.language_model.layers.26.self_attn.q_a_proj.weight",
                            "model.language_model.layers.78.eh_proj.weight")}
    if key.startswith("h"):
        return {shard for name, shard in mapping.items()
                if name.endswith(".multi_head_embedding.embedding.weight")
                or name in ("model.layers.1.self_attn.compressed_indexer.token_key_projection.weight",
                            "model.layers.2.self_attn.q_a_proj.weight", "model.layers.1.self_attn.q_a_proj.weight")}
    return set(names)


def audit_header(data, size, expected):
    require(len(data) == int.from_bytes(data[:8], "little") + 8, "bad header")
    entries = json.loads(data[8:])
    entries.pop("__metadata__", None)
    if expected is not None:
        require(set(entries) == expected, "shard disagrees with index")
    end = 0
    for record in sorted(entries.values(), key=lambda v: v["data_offsets"]):
        start, stop = record["data_offsets"]
        require(start == end and stop - start == prod(record["shape"]) * WIDTHS[record["dtype"]], "tensor")
        end = stop
    require(end + len(data) == size, "payload size")
    return entries


def model(key, root, fetch):
    repo, pin = REPOS[key]
    url = f"https://huggingface.co/{repo}/resolve/{pin}/"
    meta = root / f"{key}-metadata.json"
    if fetch:
        meta.write_bytes(read(f"https://huggingface.co/api/models/{repo}/revision/{pin}?blobs=true"))
    revision = json.loads(meta.read_bytes())
    require(revision["sha"] == pin and revision["id"] == repo, key)
    files = {v["rfilename"]: v for v in revision["siblings"]}
    weights = {n: v["size"] for n, v in files.items() if n.endswith(".safetensors")}
    hashes, headers, tensors = {}, {}, {}
    mapping, index_bytes = {}, None
    inputs = ["config.json", "README.md"]
    if key != "ma":
        inputs.append(INDEX)
    if key in ("glm", "hy", "mg"):
        inputs.append("LICENSE")
    for name in inputs:
        path = root / f"{key}-{name}"
        if fetch:
            path.write_bytes(read(url + name))
        data = path.read_bytes()
        hashes[name] = checked(data, files[name])
        if name == INDEX:
            index = json.loads(data)
            index_bytes = index["metadata"]["total_size"]
            mapping = index["weight_map"]
            require(set(mapping.values()) == set(weights), "unindexed shards")
        if name == "config.json":
            config = json.loads(data)
            config = config.get("text_config", config)
    for name in sorted(selected(key, weights, mapping)):
        require(re.fullmatch(r"[\w.-]+\.safetensors", name), name)
        path = root / f"{key}-HEAD-{name}.bin"
        size = weights[name]
        if fetch:
            prefix = read(url + name, (0, 7, size))
            count = int.from_bytes(prefix, "little")
            require(1 < count <= 2_500_000, name)
            path.write_bytes(prefix + read(url + name, (8, count + 7, size)))
        data = path.read_bytes()
        names = {n for n, s in mapping.items() if s == name} if mapping else None
        entries = audit_header(data, size, names)
        require(tensors.keys().isdisjoint(entries), "duplicate tensor")
        tensors.update(entries)
        headers[name] = dict(file_bytes=size, header_bytes=len(data), header_sha256=digest(data), entries=len(entries))
    result = dict(repo=repo, revision=pin, files_sha256=hashes, shards=len(weights),
                  files_bytes=sum(weights.values()), index_total_size=index_bytes, headers=headers)
    if len(headers) == len(weights):
        result["payload_bytes"] = sum(weights.values()) - sum(x["header_bytes"] for x in headers.values())
    result["sample"] = inspect(key, config, mapping, tensors)
    return result


def inspect(key, c, mapping, tensors):
    def describe(name):
        t = tensors[name]
        start, end = t["data_offsets"]
        return [t["dtype"], t["shape"], end - start]

    def layers(pattern):
        return sorted({int(m[1]) for name in mapping if (m := re.match(pattern, name))})

    if key.startswith("g"):
        params = [c[n] for n in ("loop_prelude_layers", "loop_layers", "loop_cycles",
                                  "loop_coda_layers", "loop_swa_window", "num_hidden_layers")]
        require(params == [26, 28, 2, 24, 128, 78], key)
        gates = {n: describe(n) for n in sorted(tensors) if n.startswith("loop_region_gate_")}
        indices = layers(r"model\.language_model\.layers\.(\d+)\.self_attn\.indexer\.")
        full = [i for i, t in enumerate(c["indexer_types"]) if t == "full"]
        require(len(full) == 21 and indices == full + [78], "indexers")
        require(len(gates) == 4 and sum(t[2] for t in gates.values()) == 24580, "gates")
        return dict(loop=params, gates=gates, main_indexers=full,
                    extra=describe("model.language_model.layers.78.eh_proj.weight"))
    if key.startswith("h"):
        sparse = [i for i, t in enumerate(c["layer_types"]) if t == "deepseek_sparse_attention"]
        require(sparse == [0, *range(1, 42, 4)] == [i for i, x in enumerate(c["swa_pattern"]) if not x]
                == layers(r"model\.layers\.(\d+)\.self_attn\.compressed_indexer\."), "sparse layers")
        require(c["layer_types"].count("sliding_attention") == 30 and c["sliding_window"] == 512
                and c["index_topk"] == 2048 and c["compressed_indexer_compress_ratio"] == 4, "budget")
        tables = {}
        for i in c["engram_layer_ids"]:
            name = f"model.layers.{i-1}.engram_layer.multi_head_embedding.embedding.weight"
            rows = sum(map(sum, c["engram_layer_head_vocab_sizes"][str(i)]))
            tables[name] = describe(name)
            require(tables[name][:2] == ["BF16", [rows, 96]], name)
        return dict(sparse=sparse, draft=layers(r"model\.dfly_layers\.(\d+)\."), tables=tables,
                    table_bytes=sum(t[2] for t in tables.values()))
    if key == "ma":
        return dict(architecture=c["architectures"], layers=c["num_hidden_layers"], draft=c["dflash_config"])
    prefix = "model.language_model.layers.0.self_attn.q_proj."
    attention = Counter(c["layer_types"])
    require(attention == {"sliding_attention": 39, "full_attention": 13}, key)
    return dict(attention=attention, head_dim=c["head_dim"], kv_heads=c["num_key_value_heads"],
                window=c["sliding_window"], max_positions=c["max_position_embeddings"],
                q_proj={n[len(prefix):]: describe(n) for n in sorted(tensors) if n.startswith(prefix)})


def audit(root, fetch):
    files = {}
    for name, (path, rev, oid) in CODE.items():
        file = root / name
        if fetch:
            file.write_bytes(read(f"https://raw.githubusercontent.com/huggingface/transformers/{rev}/{path}"))
        files[path] = dict(revision=rev, git_blob=oid, sha256=checked(file.read_bytes(), {"blobId": oid}))
    models = {k: model(k, root, fetch) for k in REPOS}
    require(sum(len(v["headers"]) for v in models.values()) == 43, "header coverage")
    return dict(transformers=files, models=models)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inputs", type=Path)
    mode.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true", help="record a new baseline")
    args = parser.parse_args()
    if args.fetch:
        with TemporaryDirectory(dir=ROOT / ".references") as temp:
            record = audit(Path(temp), True)
    else:
        record = audit(args.inputs, False)
    if args.write:
        RECORD.write_bytes((json.dumps(record, indent=2, sort_keys=True) + "\n").encode())
    require(json.loads(RECORD.read_bytes()) == record, "manifest mismatch")
    for key, v in record["models"].items():
        print(key, len(v["headers"]), v["files_bytes"], v.get("payload_bytes"), v.get("index_total_size"))
