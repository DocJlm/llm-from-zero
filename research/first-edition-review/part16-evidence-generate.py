"""Run SmolVLM on the frozen Chinese Lab103 requests, then use the original scorer."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import sys

import torch
from transformers import AutoProcessor, Idefics3ForConditionalGeneration, GenerationConfig

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/103-visual-evidence"
sys.path.insert(0, str(LAB))
from evidence_eval import load_materials, load_prepared_payload, make_header, score_packages


def write(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


@torch.inference_mode()
def main(weights, output, limit):
    spec = json.loads((ROOT/"research/manifests/part16-smolvlm-256m-instruct.json").read_bytes())
    for f in spec["files"]:
        assert digest(weights/f["name"]) == f["sha256"], f["name"]
    settings = dict(device="cpu", dtype="float32", threads=4, attention="sdpa", batch=1,
                    longest_edge=512, do_image_splitting=False, max_new_tokens=limit,
                    do_sample=False, num_beams=1, language="original Chinese requests",seed=1607,
                    torch=torch.__version__, transformers=md.version("transformers"))
    torch.manual_seed(settings["seed"])
    torch.set_num_threads(settings["threads"])
    materials = load_materials()
    run_id = "smolvlm-256m-lab103-zh-v1" if limit == 16 else "smolvlm-256m-lab103-zh-64-v1"
    header = make_header(materials, "model_predictions", run_id,
                         dict(producer=spec["model"], revision=spec["revision"], settings=settings))
    folder = LAB/"results/requests-v1"
    receipts = [json.loads(line) for line in (folder/"requests.jsonl").read_bytes().splitlines()]
    assert len(receipts)==len(materials["registry"])==90
    proc = AutoProcessor.from_pretrained(weights,local_files_only=True,use_fast=False,trust_remote_code=False)
    proc.image_processor.size = {"longest_edge":512}
    proc.image_processor.do_image_splitting = False
    model, info = Idefics3ForConditionalGeneration.from_pretrained(weights, local_files_only=True,
        weights_only=True, use_safetensors=True, dtype=torch.float32, attn_implementation="sdpa",
        output_loading_info=True)
    assert not any(info[k] for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")),info
    model.eval()
    config = GenerationConfig.from_pretrained(weights, local_files_only=True)
    config.max_new_tokens,config.do_sample,config.num_beams = limit,False,1
    eos = config.eos_token_id
    assert isinstance(eos,int)
    output.mkdir(exist_ok=False, parents=True)
    write(output/"plan.json",dict(header=header,requests=materials["registry"],started=datetime.now(timezone.utc).isoformat(),
                                  eos_token_id=eos,scope="Whole-image CPU SmolVLM comparison. No Qwen generation or training."))
    predictions=[]
    with (output/"tokens.jsonl").open("x",encoding="utf8",newline="\n") as stream:
        for receipt, expected in zip(receipts, materials["registry"],strict=True):
            assert receipt["id"] == expected["id"]
            payload=load_prepared_payload(receipt,folder,expected["request_sha256"])
            images=payload["images"]
            content=[{"type":"image"} for _ in images]+[dict(type="text",text=payload["text"])]
            prompt=proc.apply_chat_template([dict(role="user",content=content)],tokenize=False,add_generation_prompt=True)
            args=proc(text=prompt,images=images or None,return_tensors="pt")
            input_ids=args["input_ids"]
            seq=model.generate(**args,generation_config=config)
            length=input_ids.shape[1]
            assert torch.equal(seq[:,:length],input_ids)
            new=seq[0,length:].tolist()
            stopped=new[-1]==eos
            assert eos not in new[:-1] and (stopped or len(new)==config.max_new_tokens)
            raw=proc.tokenizer.decode(new[:-1] if stopped else new,skip_special_tokens=False,clean_up_tokenization_spaces=False)
            row=dict(**expected,attempt=1,status="ok" if stopped else "length",raw_text=raw,
                     finish_reason="eos" if stopped else "length",error=None)
            predictions.append(row)
            stream.write(json.dumps(dict(**row,new_ids=new,input_tokens=length,images=len(images),
                visual_placeholders=int((input_ids==model.config.image_token_id).sum()),
                input_ids_sha256=hashlib.sha256(input_ids.numpy().tobytes()).hexdigest(),
                pixel_shape=list(args["pixel_values"].shape) if images else None),ensure_ascii=False)+"\n")
            stream.flush()
            if len(predictions)%10==0:print("completed",len(predictions),flush=True)
    package=dict(header=header,shard=dict(index=0,count=1),predictions=predictions)
    write(output/"predictions.json",package)
    scores=score_packages([package],materials)
    write(output/"scores.json",scores)
    print(scores["summary"]["rows"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("weights","out"):p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--max-new-tokens",type=int,choices=[16,64],default=16)
    a=p.parse_args()
    main(a.weights,a.out,a.max_new_tokens)
