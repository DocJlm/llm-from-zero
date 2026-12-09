"""Recheck historical GPT dimensions and repeat the nine tokenizer measurements offline."""
import json
from math import prod
from pathlib import Path
import subprocess
import sys

# The embedded Python distribution omits the script directory from sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from part17_reader_zip import ROOT, read, write, digest

LAB = ROOT/"labs/29-gpt-early"
CACHE = ROOT/".references/openai"
OUTPUT = LAB/"outputs/formal-20260920/report.json"


def check():
    verified = {}
    for name in ["gpt-original-code","gpt2-release-metadata"]:
        manifest = ROOT/"research/manifests"/(name+".json")
        for f in read(manifest)["files"]:
            path = (ROOT/f["cache"]).resolve()
            assert path.is_relative_to(CACHE) and path.stat().st_size==f["bytes"]
            assert digest(path)==f["sha256"] and path not in verified
            verified[path]=f
    assert len(verified)==28
    report=read(OUTPUT)
    for file,h in report["input_sha256"].items():
        assert digest(LAB/file)==h
    shapes=read(CACHE/"finetune-transformer-lm/model/params_shapes.json")
    assert len(shapes)==146 and shapes[:2]==[[512,768],[40478,768]]
    assert all(shapes[i:i+12]==shapes[2:14] for i in range(2,len(shapes),12))
    total=sum(map(prod,shapes))
    assert total==report["gpt2018_pretrained"]["total"]==116534784
    models=[]
    gpt2=CACHE/"gpt-2"
    for model in report["gpt2_releases"]:
        label=model["release_name"]
        f=gpt2/"models"/label/"hparams.json"
        assert f in verified
        params=read(f)
        v,s,d,h,n=(params[k] for k in ("n_vocab","n_ctx","n_embd","n_head","n_layer"))
        assert [v,s,d,h,n]==[model[k] for k in ("vocabulary","context","width","heads","layers")]
        # Tied head. Per block, QKV + output + up + down, their biases and two affine norms.
        weights=(v+s)*d+n*(12*d*d+(3+1+4+1+4)*d)+2*d
        cache_bytes=2*n*h*s*(d//h)*2
        assert weights==model["total"] and d%h==0
        assert 2*weights/2**30==model["weights_GiB_if_2_bytes_each_only"]
        assert cache_bytes/2**30==model["full_MHA_KV_GiB_B1_S1024_2_bytes"]
        models.append(dict(label=label,**params,parameters=weights,kv_bytes=cache_bytes))
    assert [m["label"] for m in models]==["124M","355M","774M","1558M"]
    new=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(LAB/"tokenizer_probe.py"),
                                            "--encoder-root",str(gpt2)]))
    old=read(LAB/"data/prompt-fixture.json")
    assert verified[gpt2/"src/encoder.py"]["commit"]==new["commit"]
    for name,h in new["source_sha256"].items():
        assert verified[gpt2/name]["sha256"]==h
    assert set(old)==set(new) and len(new["cases"])==9
    assert all(new[k]==old[k] for k in old.keys()-{"python","regex"})
    budgets=report["actual_GPT2_tokenizer_prompt_budget"]
    for c,b in zip((c for c in new["cases"] if c["K"] is not None),budgets,strict=True):
        assert c["K"]==b["K"] and c["tokens"]==len(c["ids"])==b["prompt_tokens"]
        assert b["remaining_tokens"]==1024-len(c["ids"])-128 and b["fits"]
        assert b["context"]==1024 and b["reserved_new_tokens"]==128
    return dict(scope="原清单字节、参数形状与配置复算，运行固定 GPT-2 分词器。没有运行 GPT 权重，也不据此扩大历史阅读范围。",
                verified_files=len(verified),report_sha256=digest(OUTPUT),probe_sha256=digest(LAB/"tokenizer_probe.py"),
                shapes=len(shapes),gpt2018=total,gpt2=models,tokenizer=new["commit"],checksums=new["source_sha256"],
                python=[old["python"],new["python"]],regex=[old["regex"],new["regex"]],
                equal_cases=[dict(name=c["name"],tokens=c["tokens"]) for c in new["cases"]],budgets=budgets)


if __name__=="__main__":
    assert __debug__
    result=check()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["verified_files"],result["gpt2018"],result["regex"],result["equal_cases"])
