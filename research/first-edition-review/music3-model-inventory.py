"""Audit the stored shapes of one pinned component graph. No model, content or audio inputs."""
from collections import Counter,defaultdict
from pathlib import Path
from math import prod
import json
from part17_reader_zip import ROOT,read,write,digest

WORK=ROOT/".references/music3-model-inventory-20261209"
CARD=ROOT/".references/minimax-h3-primary-v1/music3/hf"
META=ROOT/".references/minimax-music3-primary-v1"
MAN=ROOT/"research/manifests/music3-model-headers-20261209.json"
DATA=ROOT/"docs/.vitepress/theme/data/music3-weights.json"
REV="fbdf52fbaaca799592917417eb05f1899f1255ec"
WIDTH={"F32":4,"BF16":2}
LABELS={"language_model":"全局语言模型","rvq_depth_decoder":"局部解码器","condition_encoder":"条件编码器",
        "transformer":"连续表示主干","vocoder":"声码器"}
INDEX={"language_model":"model.safetensors.index.json","transformer":"diffusion_pytorch_model.safetensors.index.json"}


def unique(pairs):
    d=dict(pairs)
    if len(d)!=len(pairs):
        raise ValueError("duplicate key")
    return d


def check_header(raw,total):
    assert 8+int.from_bytes(raw[:8],"little")==len(raw) and raw[8:9]==b"{"
    items=json.loads(raw[8:],object_pairs_hook=unique)
    items.pop("__metadata__",None)
    assert items
    cursor=0
    for name,t in sorted(items.items(),key=lambda pair:pair[1]["data_offsets"][0]):
        assert name and t["dtype"] in WIDTH
        assert all(type(k) is int and k>=0 for k in t["shape"])
        start,end=t["data_offsets"]
        assert type(start) is type(end) is int and start==cursor
        assert end-start==prod(t["shape"])*WIDTH[t["dtype"]]
        cursor=end
    assert cursor+len(raw)==total
    return items


def lm(g):
    h,d,n,f,v=(g[k] for k in ("hidden_size","head_dim","num_hidden_layers","intermediate_size","vocab_size"))
    assert not g["attention_bias"] and not g["tie_word_embeddings"]
    q,k=g["num_attention_heads"]*d,g["num_key_value_heads"]*d
    shapes={"model.embed_tokens":[v,h],"lm_head":[v,h],"model.norm":[h]}
    for i in range(n):
        prefix=f"model.layers.{i}."
        for layer,shape in {"input_layernorm":[h],"post_attention_layernorm":[h],
              "self_attn.q_norm":[d],"self_attn.k_norm":[d],"self_attn.q_proj":[q,h],
              "self_attn.o_proj":[h,q],"self_attn.k_proj":[k,h],"self_attn.v_proj":[k,h],
              "mlp.gate_proj":[f,h],"mlp.up_proj":[f,h],"mlp.down_proj":[h,f]}.items():
            shapes[prefix+layer]=shape
    return {k+".weight":s for k,s in shapes.items()}


def local(g):
    h,d,n,f,v=(g[k] for k in ("hidden_size","num_codebooks","num_layers","intermediate_size","audio_vocab_size"))
    shapes={"audio_embeddings":[(d-1)*v,h],"norm":[h],"pos_embedding":[g["max_position_embeddings"],h],
            "projection":[h,h]}
    for i in range(d-1):
        shapes[f"audio_heads.{i}"]=[v,h]
    for i in range(n):
        prefix=f"layers.{i}."
        for name in ("to_q","to_k","to_v","to_out"):
            shapes[prefix+"attn."+name]=[h,h]
        for layer,shape in {"input_layernorm":[h],"post_attention_layernorm":[h],
                            "down_proj":[h,f],"gate_proj":[f,h],"up_proj":[f,h]}.items():
            shapes[prefix+layer]=shape
    return {k+".weight":s for k,s in shapes.items()}


def condition(g):
    return {"layer_scale":[1],"layer_weight_logits":[g["num_condition_layers"]],
            "proj.bias":[g["out_dim"]],"proj.weight":[g["out_dim"],g["condition_hidden_dim"],3]}


def verify():
    locks={}
    used={}
    for group in ("minimax-h3-primary-v1","minimax-music3-primary-v1"):
        locks.update({v["path"]:v["sha256"] for v in read(ROOT/"research"/group/"cache-file-index.json")})
    def check(path):
        name=path.relative_to(ROOT).as_posix()
        assert locks[name]==digest(path)
        used[name]=locks[name]
        return path

    graph=read(check(CARD/"modular_model_index.json"))
    meta=read(check(META/"hf-meta-current.json"))
    manifest=read(MAN)
    assert manifest["revision"]==meta["sha"]==REV and meta["id"]=="MiniMaxAI/MiniMax-Music3"
    assert manifest["metadata_sha256"]==digest(META/"hf-meta-current.json")
    lookup=read(WORK/"api-revision.json")
    assert lookup["id"]==meta["id"] and lookup["sha"]==REV
    assert lookup["safetensors"]==meta["safetensors"]
    lengths={f["rfilename"]:f for f in lookup["siblings"]}
    assert len(lengths)==len(lookup["siblings"])
    modules={k:v[2]["subfolder"] for k,v in graph.items() if not k.startswith("_")}
    assert set(modules)==set(LABELS)|{"scheduler","tokenizer"} and all(k==v for k,v in modules.items())
    all_files={r["rfilename"] for r in meta["siblings"] if r["rfilename"].endswith(".safetensors")}
    wanted={f for f in all_files if f.split("/")[0] in modules}
    files=manifest["files"]
    assert len(files)==len(wanted)==9 and {r["name"] for r in files}==wanted
    assert all(f.startswith("qwen_7B/") for f in all_files-wanted)
    grouped=defaultdict(list)
    details=[]
    for row in files:
        directory,name=row["name"].split("/")
        item=lengths[row["name"]]
        assert item["size"]==row["file_bytes"]==item["lfs"]["size"]
        path=WORK/(row["name"]+".header")
        assert digest(path)==row["sha256"] and path.stat().st_size==row["header_bytes"]
        assert row["status"]==[206,206] and row["content_ranges"]==[[0,7],[8,row["header_bytes"]-1]]
        items=check_header(path.read_bytes(),row["file_bytes"])
        grouped[directory].append((name,items,row))
        details.append(dict(file=row["name"],tensors=len(items),header=row["header_bytes"],bytes=row["file_bytes"]))

    components=[]
    sizes={"language_model":lm,"rvq_depth_decoder":local,"condition_encoder":condition}
    for folder,label in LABELS.items():
        shapes={}
        source={}
        types=Counter()
        payload=0
        header=0
        for name,items,row in grouped[folder]:
            for key,t in items.items():
                assert key not in source
                shapes[key]=t["shape"]
                source[key]=name
                types[t["dtype"]]+=prod(t["shape"])
            payload+=row["file_bytes"]-row["header_bytes"]
            header+=row["header_bytes"]
        assert len(types)==1
        kind,count=next(iter(types.items()))
        assert payload==count*WIDTH[kind]
        if folder in INDEX:
            index=read(check(META/"hf"/folder/INDEX[folder]))
            assert index["weight_map"]==source
            assert index["metadata"]["total_size"]==payload
            if "total_parameters" in index["metadata"]:
                assert index["metadata"]["total_parameters"]==count
        if folder in sizes:
            assert sizes[folder](read(check(CARD/folder/"config.json")))==shapes
        components.append(dict(key=folder,label=label,files=len(grouped[folder]),tensors=len(shapes),
                               dtype=kind,elements=count,payload=payload,header=header))

    alt=WORK/"alternate-index.json"
    alternate=read(alt)
    old_names=set(alternate["weight_map"])
    old_files=set(alternate["weight_map"].values())
    old_path="qwen_7B/qwen_7B/"
    assert {old_path+k for k in old_files}==all_files-wanted
    assert all(k.endswith("-of-00048.safetensors") for k in old_files)
    current=set(read(META/"hf/language_model"/INDEX["language_model"])["weight_map"])
    assert len(old_names)==446 and len(old_files)==47 and len(current)==399 and current<old_names
    assert alt.stat().st_size==lengths[old_path+INDEX["language_model"]]["size"]
    api=meta["safetensors"]
    matches=[c["key"] for c in components if api["total"]==c["elements"] and api["parameters"]=={c["dtype"]:c["elements"]}]
    assert matches==["transformer"]
    totals={name:sum(c[name] for c in components) for name in ("files","tensors","elements","payload","header")}
    assert totals["payload"]+totals["header"]==sum(f["file_bytes"] for f in files)
    return dict(scope="9 份固定文件的 JSON 头与总长，2 份分片索引，3 个组件按配置反推形状。按落盘槽位计，不推断可训练参数、数值相等、运行精度或峰值占用。",
                revision=REV,manifest=digest(MAN),sources=used,excluded_by_root=Counter(k.split("/")[0] for k in all_files-wanted),
                api_revision=dict(cache=(WORK/"api-revision.json").relative_to(ROOT).as_posix(),sha256=digest(WORK/"api-revision.json"),
                                  url="https://huggingface.co/api/models/MiniMaxAI/MiniMax-Music3/revision/"+REV+"?blobs=true",
                                  scope="Compare revision id, summary and sizes. No claim of full file SHA verification."),
                alternate=dict(cache=alt.relative_to(ROOT).as_posix(),sha256=digest(alt),
                               url="https://huggingface.co/MiniMaxAI/MiniMax-Music3/resolve/"+REV+"/"+old_path+INDEX["language_model"],
                               keys=len(old_names),files=len(old_files),common_names=len(current&old_names),
                               scope="Independent directory. Index and filenames only. No payload identity claim."),
                files=details,components=components,totals=totals,metadata=api,matching_component=matches,
                shapes_checked=sum(c["tensors"] for c in components if c["key"] in sizes),
                index_names_checked=sum(c["tensors"] for c in components if c["key"] in INDEX))


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    write(DATA,dict(revision=REV,components=result["components"]))
    print(result["totals"],result["excluded_by_root"],result["components"])
