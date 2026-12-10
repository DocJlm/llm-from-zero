"""Count parameter shapes from the three fixed scaling configurations without allocating weights."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import runpy

from tokenizers import Tokenizer
import torch

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/datawhalechina--diy-llm.json"
SUB="coursework/assignment3-scaling/"


def check():
    manifest=json.loads(MANIFEST.read_bytes())
    index={r["path"]:r for r in manifest["files"]}
    evidence={}
    def path(name):
        src=SUB+name
        p=ROOT/".references"/manifest["repository"]/src
        raw=p.read_bytes()
        assert len(raw)==index[src]["bytes"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==index[src]["blob_sha"]
        evidence[src]=dict(blob=index[src]["blob_sha"],sha256=sha256(raw).hexdigest())
        return p

    config=path("配置.text").read_text("utf8")
    cases=re.findall(r"大概(\d+)M\s+d_model: (\d+)\s+num_layers: (\d+)\s+num_heads: (\d+)",config)
    assert len(cases)==3
    training=path("train.py").read_text("utf8")
    assert 'tokenizer.vocab_size' in training and 'd_ff=args.d_model*4' in training
    assert 'parser.add_argument("--context_length", type=int, default=128)' in training
    vocab=Tokenizer.from_file(str(path("tokenizer.json"))).get_vocab_size(with_added_tokens=False)
    model=runpy.run_path(str(path("model.py")))["BasicsTransformerLM"]
    output=[]
    with torch.device("meta"):
        for approx,width,layers,heads in cases:
            d,l,h=map(int,(width,layers,heads))
            net=model(vocab_size=vocab,context_length=128,d_model=d,num_layers=l,num_heads=h,d_ff=4*d,
                      attn_pdrop=0.1,residual_pdrop=0.1)
            assert all(t.device.type=="meta" for t in net.parameters())
            parts={name:sum(p.numel() for p in child.parameters()) for name,child in net.named_children()}
            total=net.get_num_params(non_embedding=False);non=net.get_num_params()
            embeddings=parts["token_embeddings"]+parts["position_embeddings"]
            assert sum(parts.values())==total and total-embeddings==non
            assert parts["token_embeddings"]==parts["lm_head"]==vocab*d and parts["position_embeddings"]==128*d
            assert net.lm_head.weight is not net.token_embeddings.weight
            estimate=12*l*d*d
            output.append(dict(source_label_millions=int(approx),d_model=d,layers=l,heads=h,head_width=d//h,
                               block_leading_term=estimate,parts=parts,all_parameters=total,
                               input_and_position_embeddings=embeddings,reported_non_embedding=non))
    return dict(commit=manifest["commit"],vocabulary=vocab,context=128,torch=torch.__version__,
                device="meta",files=evidence,counts=output,scope="只构建参数形状；没有前向、反向、训练、抽样、计时或显存测量。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
