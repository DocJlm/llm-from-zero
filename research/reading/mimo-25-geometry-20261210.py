"""Compare fixed MiMo configuration, model-card labels, weight indices and two tensor headers."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1]/".references/mimo-25-config-20261210"
PINS = {"MiMo-V2.5":"e810e497e21470fcaa726f403ecbf2c369cddb13",
        "MiMo-V2.5-Pro":"c3b82a1356f9b15a1b903d7840f5277ce5944e70"}
TEXTS = ("README.md", "config.json", "modeling_mimo_v2.py", "model.safetensors.index.json")


def cached(folder, name, blob_url, fetch):
    path=folder/name
    if fetch and not path.is_file():
        with urlopen(blob_url+name,timeout=45) as response:
            raw=response.read(20_000_001)
        assert len(raw)<=20_000_000
        with path.open("xb") as out:
            out.write(raw)
    return path.read_bytes()


def header(folder, shard, blob_url, fetch):
    path=folder/(shard+".header.json")
    if fetch and not path.is_file():
        def part(first,last):
            request=Request(blob_url+shard+f"?header_range={first}-{last}",
                            headers={"Range":f"bytes={first}-{last}","Accept-Encoding":"identity"})
            with urlopen(request,timeout=45) as res:
                wanted=rf"bytes {first}-{last}/[0-9]+"
                assert res.status==206 and re.fullmatch(wanted,res.headers.get("Content-Range","")), "range not honored"
                raw=res.read(last-first+2)
            assert len(raw)==last-first+1
            return raw
        length=int.from_bytes(part(0,7),"little")
        assert 2<=length<=8_000_000
        raw=part(8,length+7)
        json.loads(raw)
        with path.open("xb") as out:
            out.write(raw)
    return path.read_bytes()


def inspect(name,rev,fetch):
    folder=CACHE/name/rev
    folder.mkdir(parents=True,exist_ok=True)
    url=f"https://huggingface.co/XiaomiMiMo/{name}/resolve/{rev}/"
    raw={n:cached(folder,n,url,fetch) for n in TEXTS}
    card=raw["README.md"].decode("utf8")
    code=raw["modeling_mimo_v2.py"].decode("utf8")
    cfg=json.loads(raw["config.json"])
    index=json.loads(raw["model.safetensors.index.json"])
    mapping=index["weight_map"]
    assert 'config.hybrid_layer_pattern[layer_idx] == 1' in code
    assert 'getattr(config, "swa_num_key_value_heads", config.num_key_value_heads)' in code
    assert 'self.q_size + self.k_size + self.v_size' in code
    assert '| **Num KV Heads** | 8 (GQA) | 8 (GA) / 4 (SWA) |' in card
    pattern=cfg["hybrid_layer_pattern"]
    assert len(pattern)==cfg["num_hidden_layers"] and set(pattern)=={0,1}
    local=[i for i,k in enumerate(pattern) if k]
    global_layers=[i for i,k in enumerate(pattern) if not k]
    experts=defaultdict(set)
    for key in mapping:
        rule=re.fullmatch(r"model\.layers\.(\d+)\.mlp\.experts\.(\d+)\.down_proj\.weight",key)
        if rule:
            layer,expert=map(int,rule.groups())
            experts[layer].add(expert)
    for i,v in enumerate(cfg["moe_layer_freq"]):
        assert experts[i]==(set(range(cfg["n_routed_experts"])) if v else set())
        assert (f"model.layers.{i}.self_attn.attention_sink_bias" in mapping)==bool(pattern[i])
    layer_pair=[global_layers[0],local[0]]
    keys=[f"model.layers.{i}.self_attn.qkv_proj.weight" for i in layer_pair]
    shard=mapping[keys[0]]
    assert mapping[keys[1]]==shard
    raw_header=header(folder,shard,url,fetch)
    tensors=json.loads(raw_header)
    byte_widths={}
    shapes={}
    for layer,key in zip(layer_pair,keys,strict=True):
        prefix="swa_" if pattern[layer] else ""
        group="SWA" if prefix else "GA"
        qh,kh,kd,vd=[cfg[prefix+k] for k in ("num_attention_heads","num_key_value_heads","head_dim","v_head_dim")]
        item=tensors[key]
        assert item["shape"]==[qh*kd+kh*(kd+vd),cfg["hidden_size"]]
        assert item["dtype"]=="F8_E4M3" and item["data_offsets"][1]-item["data_offsets"][0]==item["shape"][0]*item["shape"][1]
        shapes[group]=dict(layer=layer,key=key,shape=item["shape"],q_heads=qh,kv_heads=kh,k_dim=kd,v_dim=vd,dtype=item["dtype"])
        byte_widths[group]=2*kh*(kd+vd)
    payloads=[]
    for length in (128,4096,cfg["max_position_embeddings"]):
        global_bytes=len(global_layers)*length*byte_widths["GA"]
        local_bytes=len(local)*min(length,cfg["sliding_window_size"])*byte_widths["SWA"]
        full=int(length*(len(global_layers)*byte_widths["GA"]+len(local)*byte_widths["SWA"]))
        actual=global_bytes+local_bytes
        payloads.append(dict(tokens=length,global_bytes=global_bytes,window_bytes=local_bytes,total=actual,
                             all_layers_unwindowed=full,ratio=str(Fraction(actual,full))))
    heads=Counter(k.split(".")[0] for k in mapping)
    mtp=sorted({int(m[1]) for k in mapping if (m:=re.match(r"model\.mtp\.layers\.(\d+)\.",k))})
    assert mtp==[0,1,2] and ('vision_config' in cfg)==('visual' in heads) and ('audio_config' in cfg)==('audio_encoder' in heads)
    return dict(revision=rev,source_sha256={k:sha256(b).hexdigest() for k,b in raw.items()},
                card_license_label="mit" if "license: mit" in card else None,card_has_use_section="## Use Restrictions" in card,
                global_layers=global_layers,window_layers=local,moe_layers=sum(cfg["moe_layer_freq"]),
                routed_experts=cfg["n_routed_experts"],experts_per_token=cfg["num_experts_per_tok"],
                max_positions=cfg["max_position_embeddings"],window=cfg["sliding_window_size"],
                shapes=shapes,header=dict(shard=shard,json_bytes=len(raw_header),sha256=sha256(raw_header).hexdigest()),
                index_entries=len(mapping),index_shards=len(set(mapping.values())),declared_storage=index["metadata"]["total_size"],
                index_prefixes=dict(heads),indexed_mtp_layers=mtp,payloads=payloads)


if __name__=="__main__":
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true",help="retrieve the pinned text files and bounded header ranges if missing")
    args=parser.parse_args()
    data={n:inspect(n,rev,args.fetch) for n,rev in PINS.items()}
    print(json.dumps(data,ensure_ascii=False,indent=2))
