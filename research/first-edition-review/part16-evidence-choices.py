"""Compare three fixed continuations on all boolean Lab103 requests and gray-image controls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image
import torch
from transformers import AutoProcessor, Idefics3ForConditionalGeneration

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"labs/103-visual-evidence"
sys.path.insert(0,str(LAB))
from evidence_eval import load_materials, load_prepared_payload

CHOICES=("yes","no","unknown")


def read(p):
    return json.loads(p.read_bytes())


def write(p,data):
    p.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


@torch.inference_mode()
def run(weights,out):
    spec=read(ROOT/"research/manifests/part16-smolvlm-256m-instruct.json")
    for r in spec["files"]:
        with (weights/r["name"]).open("rb") as f:
            assert hashlib.file_digest(f,"sha256").hexdigest()==r["sha256"]
    torch.set_num_threads(4)
    proc=AutoProcessor.from_pretrained(weights,local_files_only=True,use_fast=False,trust_remote_code=False)
    proc.image_processor.size={"longest_edge":512}
    proc.image_processor.do_image_splitting=False
    model=Idefics3ForConditionalGeneration.from_pretrained(weights,local_files_only=True,use_safetensors=True,
        weights_only=True,dtype=torch.float32,attn_implementation="sdpa").eval()
    tokenizer=proc.tokenizer
    eos=model.generation_config.eos_token_id
    endings={word:tokenizer.encode(" "+word,add_special_tokens=False)+[eos] for word in CHOICES}
    materials=load_materials()
    selected={r["id"] for r in materials["rows"] if r["answer_kind"]=="boolean"}
    folder=LAB/"results/requests-v1"
    receipts=[json.loads(x) for x in (folder/"requests.jsonl").read_bytes().splitlines()]
    out.mkdir(parents=True,exist_ok=False)
    write(out/"plan.json",dict(revision=spec["revision"],device="CPU FP32",threads=4,attention="sdpa",
          longest_edge=512,splitting=False,candidate_suffix_ids=endings,ids=sorted(selected),
          ranking="Sum of unrounded next-token log probabilities, including leading space and EOS. Tie order yes, no, unknown.",
          controls="Original RGB versus uniform RGB 128 with identical per-occurrence sizes, order, and prompt. No-image stays empty."))
    def evaluate(prompt,images):
        x=proc(text=prompt,images=images or None,return_tensors="pt")
        length=x["input_ids"].shape[1]
        size=max(map(len,endings.values()))
        ids=x["input_ids"].repeat(3,1)
        tails=torch.full((3,size),tokenizer.pad_token_id,dtype=ids.dtype)
        masks=torch.zeros_like(tails)
        for i,tail in enumerate(endings.values()):
            tails[i,:len(tail)]=torch.tensor(tail)
            masks[i,:len(tail)]=1
        inputs=dict(input_ids=torch.cat((ids,tails),dim=1),attention_mask=torch.cat((x["attention_mask"].repeat(3,1),masks),dim=1))
        for k in ("pixel_values","pixel_attention_mask"):
            if k in x:inputs[k]=x[k].expand(3,*x[k].shape[1:]).contiguous()
        logits=model(**inputs,use_cache=False).logits[:,length-1:length+size-1]
        values=logits.float().log_softmax(-1).gather(-1,tails.unsqueeze(-1)).squeeze(-1)
        logs={word:values[i,:len(endings[word])].tolist() for i,word in enumerate(CHOICES)}
        return dict(input_tokens=length,input_ids_sha256=hashlib.sha256(ids[0].numpy().tobytes()).hexdigest(),
                    per_token_logps=logs,choice=max(CHOICES,key=lambda word:sum(logs[word])))
    rows=[]
    for receipt,registered in zip(receipts,materials["registry"],strict=True):
        if receipt["id"] not in selected:continue
        assert receipt["id"]==registered["id"]
        payload=load_prepared_payload(receipt,folder,registered["request_sha256"])
        images=payload["images"]
        content=[dict(type="image") for _ in images]+[dict(type="text",text=payload["text"])]
        prompt=proc.apply_chat_template([dict(role="user",content=content)],tokenize=False,add_generation_prompt=True)
        original=evaluate(prompt,images)
        gray=evaluate(prompt,[Image.new("RGB",im.size,(128,128,128)) for im in images])
        assert original["input_ids_sha256"]==gray["input_ids_sha256"]
        if not images:assert original==gray
        rows.append(dict(**registered,original=original,gray=gray))
        if len(rows)%10==0:print("ranked",len(rows),flush=True)
    assert len(rows)==len(selected)==52
    write(out/"scores.json",rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("weights","out"):p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    run(args.weights,args.out)
