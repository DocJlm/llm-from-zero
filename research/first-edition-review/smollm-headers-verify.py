"""Check the fixed local headers independently against model configs, then run the reviewed examples."""
import hashlib
import json
from math import prod
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

from part17_reader_zip import HERE, ROOT, digest, read, write

WORK = ROOT / ".references/smollm-headers-20261209"
BASE = ROOT / ".references/smollm-primary"


def expected(config):
    d,f = config["hidden_size"],config["intermediate_size"]
    assert config["tie_word_embeddings"] and d % config["num_attention_heads"]==0
    kv = d//config["num_attention_heads"]*config["num_key_value_heads"]
    pieces = {"input_layernorm":[d],"post_attention_layernorm":[d],"mlp.gate_proj":[f,d],
              "mlp.up_proj":[f,d],"mlp.down_proj":[d,f],"self_attn.k_proj":[kv,d],
              "self_attn.v_proj":[kv,d],"self_attn.q_proj":[d,d],"self_attn.o_proj":[d,d]}
    result = {"model.embed_tokens.weight":[config["vocab_size"],d],"model.norm.weight":[d]}
    for i in range(config["num_hidden_layers"]):
        for key,shape in pieces.items():
            result[f"model.layers.{i}.{key}.weight"] = shape
    return result


def examples():
    # Use only the three previously inspected cookbook snippets and the original validation code.
    file = ROOT/"research/reading/smollm-validate.py"
    source = file.read_text("utf8")
    dest = "research/first-edition-review/smollm-headers-examples.json"
    source = source.replace("research/reading/smollm-validation.json",dest)
    scope = {"__file__":str(file),"__name__":"__main__"}
    with redirect_stdout(StringIO()):
        exec(compile(source,str(file),"exec"),scope)
    report = read(ROOT/dest)
    report["not_run"] = ["No full SmolLM weights or inference", "No model training or published evaluation"]
    write(ROOT/dest,report)
    lengths = [100,120,300,350]
    assert scope["packing_ns"]["pack_lengths"](iter(lengths),512)==[470,400]
    groups = [[350,120],[300,100]]
    boundaries = []
    for group in groups:
        ids = [i for i,n in enumerate(group) for _ in range(n)]
        usable = sum(a==b for a,b in zip(ids,ids[1:]))
        boundaries.append(dict(positions=len(ids),within_examples=usable,within_pack=len(ids)-1))
    assert sum(r["within_examples"] for r in boundaries)==866
    assert sum(r["within_pack"] for r in boundaries)==868
    return scope["model_ns"],boundaries


if __name__=="__main__":
    assert __debug__
    code,boundaries = examples()
    checked = {}
    for key,info in read(HERE/"smollm-headers.json").items():
        config_path = BASE/key/"config.json"
        config = read(config_path)
        assert digest(BASE/key/"api.json")==info["api_sha256"]
        actual = {}
        for receipt in info["headers"]:
            raw = (WORK/(key+"-"+receipt["url"].split("/")[-1]+".header")).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==receipt["header_sha256"]
            assert len(raw)==8+int.from_bytes(raw[:8],"little")==receipt["header_bytes"]
            h = json.loads(raw[8:])
            h.pop("__metadata__",None)
            assert not actual.keys() & h.keys()
            assert all(t["dtype"]=="BF16" and t["shape"] for t in h.values())
            actual.update({k:t["shape"] for k,t in h.items()})
        assert actual==expected(config),key
        count = sum(prod(x) for x in actual.values())
        spec = code["models"][key.split("-")[-1]]
        assert count==code["budget"](spec)[0]==info["stored"]==info["api_elements"]
        assert 2*count+sum(x["header_bytes"] for x in info["headers"])==info["total_bytes"]
        checked[key] = dict(config=digest(config_path),tensors=len(actual),elements=count,
                            max_positions=config["max_position_embeddings"],shapes_equal=True)
    write(Path(__file__).with_suffix(".json"),dict(checked=checked,packing=boundaries,iterator=True))
    print(checked,boundaries)
