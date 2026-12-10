"""Compare the six student configs with the model hub's parameter inventory and the smallest tensor header."""
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
import struct

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = ROOT/".references/r1-distill-geometry"
REVISIONS = {
    "Qwen-1.5B":"ad9f0ae0864d7fbcd1cd905e3c6c5b069cc8b562",
    "Qwen-7B":"916b56a44061fd5cd7d6a8fb632557ed4f724f60",
    "Qwen-14B":"1df8507178afcc1bef68cd8c393f61a886323761",
    "Qwen-32B":"711ad2ea6aa40cfca18895e8aca02ab92df1a746",
    "Llama-8B":"6a6f4aa4197940add57724a7707d069478df56b1",
    "Llama-70B":"b1c0b44b4369b597ad119a196caf79a9c40e141e",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def geometry(name, revision):
    folder = REF/name
    config = json.loads((folder/"config.json").read_bytes())
    meta = json.loads((folder/"model.json").read_bytes())
    assert meta["sha"] == revision and meta["id"] == "deepseek-ai/DeepSeek-R1-Distill-"+name
    hidden, intermediate, layers, heads, kvheads, vocab = [config[key] for key in (
        "hidden_size","intermediate_size","num_hidden_layers","num_attention_heads","num_key_value_heads","vocab_size")]
    width = config.get("head_dim", hidden//heads)
    query, kv = heads*width, kvheads*width
    assert not config["tie_word_embeddings"] and config["torch_dtype"] == "bfloat16"
    qkv_bias = query+2*kv if config["model_type"] == "qwen2" else 0
    groups = dict(embedding_and_output=2*hidden*vocab, final_norm=hidden,
                  attention_projections=layers*hidden*(2*query+2*kv), attention_bias=layers*qkv_bias,
                  mlp=layers*3*hidden*intermediate, layer_norms=layers*2*hidden)
    count = sum(groups.values())
    assert meta["safetensors"] == {"parameters":{"BF16":count},"total":count}
    return dict(model=meta["id"],revision=revision,config_url=f"https://huggingface.co/{meta['id']}/blob/{revision}/config.json",
                config_sha256=digest(folder/"config.json"),api_response_sha256=digest(folder/"model.json"),
                hidden=hidden,intermediate=intermediate,layers=layers,heads=heads,kv_heads=kvheads,
                head_dim=width,vocabulary=vocab,parts=groups,parameters=count,
                weight_payload_bytes=2*count,kv_bytes_per_token=2*2*layers*kv)


def check_header(small):
    path = REF/"Qwen-1.5B/weight-header.bin"
    raw = path.read_bytes()
    size, = struct.unpack("<Q",raw[:8])
    assert size == len(raw)-8
    tensors = json.loads(raw[8:])
    tensors.pop("__metadata__")
    offset = 0
    for row in sorted(tensors.values(),key=lambda x:x["data_offsets"][0]):
        start,end = row["data_offsets"]
        assert row["dtype"] == "BF16" and offset == start and end-start == 2*prod(row["shape"])
        offset = end
    assert offset == small["weight_payload_bytes"]
    shapes = {k:tensors[k]["shape"] for k in ("model.embed_tokens.weight","lm_head.weight",
              "model.layers.0.self_attn.q_proj.weight","model.layers.0.self_attn.k_proj.weight",
              "model.layers.0.self_attn.v_proj.weight","model.layers.0.self_attn.q_proj.bias",
              "model.layers.0.self_attn.k_proj.bias","model.layers.0.self_attn.v_proj.bias")}
    assert shapes["model.embed_tokens.weight"] == shapes["lm_head.weight"] == [small["vocabulary"],small["hidden"]]
    return dict(header_bytes=len(raw),sha256=digest(path),tensor_count=len(tensors),payload_bytes=offset,shapes=shapes)


def compare_base(student):
    folder = REF/"base-Math-1.5B"
    config = json.loads((folder/"config.json").read_bytes())
    meta = json.loads((folder/"model.json").read_bytes())
    assert meta["sha"] == "4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2" and config["tie_word_embeddings"]
    def inventory(directory):
        raw = (directory/"weight-header.bin").read_bytes()
        assert struct.unpack("<Q",raw[:8]) == (len(raw)-8,)
        header = json.loads(raw[8:])
        header.pop("__metadata__")
        return {k:(v["dtype"],v["shape"]) for k,v in header.items()}
    base = inventory(folder)
    child = inventory(REF/"Qwen-1.5B")
    output = child.pop("lm_head.weight")
    assert base == child and base["model.embed_tokens.weight"] == output
    elements = sum(prod(shape) for dtype,shape in base.values() if dtype == "BF16")
    assert elements == meta["safetensors"]["total"]
    delta = student["parameters"]-elements
    assert delta == prod(output[1])
    return dict(model=meta["id"],revision=meta["sha"],sha256={name:digest(folder/name) for name in
                ("config.json","model.json","weight-header.bin")},parameters=elements,tensor_count=len(base),
                extra_shape=output[1],extra_elements=delta,extra_bytes=2*delta)


def verify():
    rows = {name:geometry(name,revision) for name,revision in REVISIONS.items()}
    paper = REF/"paper-v1.html"
    html = BeautifulSoup(paper.read_bytes(),"html.parser")
    paper_tables = {}
    for part in ("S3.T5","S4.T6"):
        table = html.find(id=part)
        paper_tables[part] = {cells[0]:cells[1:3] for tr in table.select("tr")
                              if (cells := [cell.get_text(" ",strip=True) for cell in tr.find_all(["th","td"])])
                              and (cells[0].startswith("DeepSeek-R1-") or cells[0]=="QwQ-32B-Preview")}
    official = ROOT/".references/deepseek-ai/DeepSeek-R1/README.md"
    raw = official.read_text(encoding="utf8")
    manifest = json.loads((ROOT/"research/manifests/deepseek-ai--DeepSeek-R1.json").read_bytes())
    item, = (r for r in manifest["files"] if r["path"] == "README.md")
    assert digest(official) == item["sha256"]
    score = re.search(r"\|\s*QwQ-32B-Preview\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)",raw).groups()
    assert list(score) == ["44.0","60.0"] and paper_tables["S3.T5"]["QwQ-32B-Preview"] == ["50.0","60.0"]
    for name in rows:
        model=rows[name]["model"].split("/")[-1]
        assert model in paper_tables["S3.T5"]
        base, = re.findall(r"\|\s*"+re.escape(model)+r"\s*\|\s*\[([^\]]+)\]\(https://huggingface.co/",raw)
        rows[name]["base"] = base
    return dict(models=rows,smallest_header=check_header(rows["Qwen-1.5B"]),base_comparison=compare_base(rows["Qwen-1.5B"]),
                arithmetic="BF16 non-quantized weight payload and unpadded, unshared batch-of-one full-length KV cache per token.",
                paper_url="https://arxiv.org/html/2501.12948v1",paper_sha256=digest(paper),paper_tables=paper_tables,
                readme_commit=manifest["commit"],readme_sha256=item["sha256"],readme_qwq=list(score))


if __name__ == "__main__":
    assert __debug__
    result = verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["smallest_header"],result["readme_qwq"])
