"""Exercise three pinned temporal assembly methods with counters in place of both networks."""
import ast
import json
from pathlib import Path
from math import prod,ceil
from types import SimpleNamespace,MethodType
import sys
import torch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from part17_reader_zip import ROOT,HERE,read,write,digest

FILE=ROOT/".references/h3-duration-20261209/autoencoder_kl_minimax_h3.py"
CONFIG=ROOT/".references/minimax-h3-primary-v1/h3/hf/vae/config.json"
PINS=ROOT/"research/minimax-h3-primary-v1"
PIN="4c3c9745ee27d16ff343c4998244bad41cd8f4213f0029cf7ce11ebb6d72ca1b"


def selected():
    assert digest(FILE)==PIN and FILE.stat().st_size==41697
    program=ast.parse(FILE.read_text("utf8"))
    ae,=[n for n in program.body if isinstance(n,ast.ClassDef) and n.name=="AutoencoderKLMiniMaxH3"]
    lines={"_blend":(668,686),"_encode":(765,791),"_decode":(793,842)}
    functions=[]
    for method in ae.body:
        if isinstance(method,ast.FunctionDef) and method.name in lines:
            assert (method.lineno,method.end_lineno)==lines[method.name] and not method.decorator_list
            functions.append(method)
    assert len(functions)==3
    env={"torch":torch}
    exec(compile(ast.Module(body=functions,type_ignores=[]),"<reviewed H3 temporal helpers>","exec"),env)
    return {name:env[name] for name in lines},lines


def exercise():
    torch.set_num_threads(1)
    funcs,lines=selected()
    cfg=read(CONFIG)
    entry,=[r for r in read(PINS/"cache-file-index.json") if r["path"]==CONFIG.relative_to(ROOT).as_posix()]
    assert digest(CONFIG)==entry["sha256"]
    length=cfg["clip_length"]
    drop=cfg["token_drop"]
    ratio=prod(cfg["temporal_downsample_factors"])
    keep=ceil(length/ratio)
    head=-length%ratio
    shared=-drop%keep
    overlap=max(shared*ratio-head,0)
    assert (length,drop,ratio,keep,head,shared,overlap)==(17,3,4,5,3,2,5)
    probe=SimpleNamespace(config=SimpleNamespace(**cfg),frame_pre_padding=head,temporal_compression_ratio=ratio,
                          token_overlap=shared,tokens_chunk_size=keep,frame_overlap=overlap)
    probe._blend=MethodType(funcs["_blend"],probe)
    enc,dec=[],[]
    def encode_counter(x):
        size=x.shape[2]
        assert size in (1,17)
        enc.append(size)
        return torch.zeros(1,1,ceil(size/ratio),1,1)
    def decode_counter(x):
        size=x.shape[2]
        dec.append(size)
        return torch.zeros(1,1,size*ratio,1,1)
    probe._encode_clip,probe._decode_clip=encode_counter,decode_counter
    def run_encode(size):
        enc.clear()
        return funcs["_encode"](probe,torch.zeros(1,1,size,1,1))
    assert run_encode(1).shape[2]==1 and enc==[1]
    assert run_encode(17).shape[2]==2 and enc==[17]
    rows=[]
    for cell in read(HERE/"h3-duration-grid.json")["intervals"]:
        n=cell["output"]
        latent=run_encode(n)
        assert enc==[17]*(n//17+1) and latent.shape[2]==cell["video_latents"]
        dec.clear()
        assembled=funcs["_decode"](probe,latent)
        assert dec==[7]*(n//17) and assembled.shape[2]==n
        rows.append(dict(frames=n,encode_clips=len(enc),pad=len(enc)*17-n,positions=latent.shape[2],
                         decode_clips=len(dec),decoder_window=7,restored=assembled.shape[2]))
    return dict(torch=torch.__version__,config=entry,source_sha256=PIN,source_lines=lines,
                scope="仅运行三段已核方法。用形状计数代替两个网络，保留时间切块、拼接、尾裁与重叠融合。零张量只核长度。没有权重、媒体、生成或质量结论。",
                encoded_single_frame=1,encoded_full_17=2,cases=rows)


if __name__=="__main__":
    assert __debug__
    result=exercise()
    write(Path(__file__).with_suffix(".json"),result)
    print(len(result["cases"]),result["cases"][7])
