"""Check six release configs/tokenizers and the exact space-to-depth permutation on labelled grids."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, fields
from types import SimpleNamespace
from typing import Optional, Union
import numpy as np
from hashlib import sha256
from importlib.metadata import version
import ast
import json
from pathlib import Path
from math import prod
import torch
from tokenizers import Tokenizer

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REF=ROOT/".references/smolvlm-family"


def grids():
    src=ROOT/".venv-dense/Lib/site-packages/transformers/models/idefics3/modeling_idefics3.py"
    cls=next(n for n in ast.parse(src.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name=="Idefics3Connector")
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=="pixel_shuffle")
    ctx={}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),"exec"),ctx)
    outputs=[]
    for side,ratio in [(32,4),(27,3),(4,2)]:
        channels=2
        labelled=torch.arange(side*side*channels).reshape(1,side*side,channels)
        transformed=ctx["pixel_shuffle"](None,labelled,ratio)
        expected=[]
        for y in range(0,side,ratio):
            for x in range(0,side,ratio):
                expected.append([((y+dy)*side+(x+dx))*channels+c
                                 for dy in range(ratio) for dx in range(ratio) for c in range(channels)])
        assert transformed.tolist()==[expected]
        outputs.append(dict(side=side,ratio=ratio,input=list(labelled.shape),output=list(transformed.shape),
                            checked_elements=labelled.numel(),first_group=expected[0]))
    return dict(implementation_sha256=sha256(src.read_bytes()).hexdigest(),grids=outputs)


def video_sampling():
    src=ROOT/".venv-dense/Lib/site-packages/transformers"
    meta_source=src/"video_utils.py"
    process_source=src/"models/smolvlm/video_processing_smolvlm.py"
    metadata=next(n for n in ast.parse(meta_source.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name=="VideoMetadata")
    sampler=next(n for n in ast.walk(ast.parse(process_source.read_bytes())) if isinstance(n,ast.FunctionDef) and n.name=="sample_frames")
    env=dict(Mapping=Mapping,Optional=Optional,Union=Union,dataclass=dataclass,fields=fields,np=np)
    exec(compile(ast.Module(body=[metadata,sampler],type_ignores=[]),str(process_source),"exec"),env)
    settings=json.loads((REF/"SmolVLM2-256M-Video-Instruct/preprocessor_config.json").read_bytes())["video_sampling"]
    config=SimpleNamespace(fps=settings["fps"],num_frames=settings["max_frames"])
    cases=[]
    for duration in (6,66,67,70):
        meta=env["VideoMetadata"](total_num_frames=12*duration,fps=12.0,duration=duration)
        ix=env["sample_frames"](config,meta).tolist()
        meta.frames_indices=ix
        assert len(ix)==min(duration,64) and ix==sorted(set(ix))
        assert all(t==i/12 for t,i in zip(meta.timestamps,ix,strict=True))
        cases.append(dict(seconds=duration,selected=ix,timestamps=meta.timestamps))
    assert cases[0]["selected"]==[0,14,28,42,56,71]
    assert [(c["selected"][0],c["selected"][-1]) for c in cases[1:]]==[(0,791),(12,792),(12,828)]
    return dict(source_sha256=sha256(process_source.read_bytes()).hexdigest(),cases=cases,
                scope="Actual installed sampler on synthetic constant-rate metadata. No video decoding, prompt construction or video model generation.")


def weight_shapes(folder):
    tensors={}
    parts={}
    index=folder/"model.safetensors.index.json"
    mapping=json.loads(index.read_bytes())["weight_map"] if index.is_file() else None
    totals=Counter()
    for p in sorted(folder.glob("*.safetensors.header")):
        blob=p.read_bytes()
        assert int.from_bytes(blob[:8],"little")==len(blob)-8
        hdr=json.loads(blob[8:])
        hdr.pop("__metadata__",None)
        shard=p.name.removesuffix(".header")
        if mapping:
            assert set(hdr)=={k for k,s in mapping.items() if s==shard}
        end=0
        for k,t in sorted(hdr.items(),key=lambda row:row[1]["data_offsets"]):
            a,b=t["data_offsets"]
            assert k not in tensors and a==end and b-a==prod(t["shape"])*{"BF16":2,"F32":4}[t["dtype"]]
            tensors[k]=t
            end=b
            totals[t["dtype"]]+=prod(t["shape"])
        parts[shard]=dict(header_bytes=len(blob),sha256=sha256(blob).hexdigest(),payload=end)
    assert parts and (mapping is None or set(tensors)==set(mapping))
    return dict(shards=parts,tensors=len(tensors),elements_by_dtype=totals,
                connector=tensors["model.connector.modality_projection.proj.weight"]["shape"])


def changes_2b():
    def shapes(name):
        result={}
        for path in (REF/name).glob("*.safetensors.header"):
            entries=json.loads(path.read_bytes()[8:])
            entries.pop("__metadata__",None)
            result.update({k:v["shape"] for k,v in entries.items()})
        return result
    old=shapes("SmolVLM-Instruct")
    new=shapes("SmolVLM2-2.2B-Instruct")
    assert set(old)==set(new)
    diff={k:[old[k],new[k]] for k in sorted(old) if old[k]!=new[k]}
    assert set(diff)=={"lm_head.weight","model.text_model.embed_tokens.weight"}
    return dict(tensor_names=len(old),changed=diff,extra_elements=sum(prod(b)-prod(a) for a,b in diff.values()))


def configs():
    releases={}
    for path in sorted(REF.glob("*/config.json")):
        base=path.parent
        cfg=json.loads(path.read_bytes())
        proc=json.loads((base/"processor_config.json").read_bytes())
        tokenizer=Tokenizer.from_file(str(base/"tokenizer.json"))
        vision=cfg["vision_config"]
        side=vision["image_size"]//vision["patch_size"]
        ratio=cfg["scale_factor"]
        assert side%ratio==0 and (side//ratio)**2==proc["image_seq_len"]
        labels=[f"<row_{r}_col_{c}>" for r in range(1,7) for c in range(1,7)]
        codes=[tokenizer.encode(label,add_special_tokens=False) for label in labels]
        counts=Counter(len(v.ids) for v in codes)
        assert len(counts)==1 and all(tokenizer.decode(v.ids,skip_special_tokens=False)==l for l,v in zip(labels,codes))
        boundary=tokenizer.encode("<row_1_col_7>",add_special_tokens=False)
        weights=weight_shapes(base)
        assert weights["connector"][0]==cfg["text_config"]["hidden_size"]
        visual_width=weights["connector"][1]//(ratio*ratio)
        assert weights["connector"][1]==visual_width*ratio**2
        releases[base.name]=dict(weights=weights,visual_width_from_projection=visual_width,size=vision["image_size"],patch=vision["patch_size"],ratio=ratio,
                                 grid=side,feature_tokens_per_view=proc["image_seq_len"],
                                 rows_by_token_count=counts,sample_ids=codes[0].ids,sample_tokens=codes[0].tokens,
                                 outside_six_by_six=boundary.ids)
    assert len(releases)==6
    return releases


if __name__=="__main__":
    assert __debug__
    data=dict(configs=configs(),shape_changes_2b=changes_2b(),shuffle=grids(),video=video_sampling(),tokenizers=version("tokenizers"),torch=str(torch.__version__),
              scope="Six published configurations and actual isolated marker encodings. First-generation installed shuffle executed on synthetic integer grids. No comparison of generation quality here.")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2)+"\n").encode())
    print([(n,row["rows_by_token_count"]) for n,row in data["configs"].items()])
