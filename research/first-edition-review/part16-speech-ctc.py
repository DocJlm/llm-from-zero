"""Run the fixed English wav2vec 2.0 CTC checkpoint on the LibriSpeech clock conditions."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

ROOT=Path(__file__).resolve().parents[2]
SAMPLES=ROOT/"docs/public/labs/clock-asr-samples"
sys.path.insert(0,str(ROOT/"labs/105-speech-recognition"))
from ctc_math import collapse
from asr_metrics import align_units


def read(p):return json.loads(p.read_bytes())


@torch.inference_mode()
def run(weights,out):
    spec=read(ROOT/"research/manifests/part16-wav2vec-960h.json")
    for f in spec["files"]:
        with (weights/f["name"]).open("rb") as h:assert hashlib.file_digest(h,"sha256").hexdigest()==f["sha256"]
    torch.set_num_threads(4)
    torch.manual_seed(1609)
    processor=Wav2Vec2Processor.from_pretrained(weights,local_files_only=True)
    model,info=Wav2Vec2ForCTC.from_pretrained(weights,local_files_only=True,weights_only=True,
        use_safetensors=True,dtype=torch.float32,attn_implementation="sdpa",output_loading_info=True)
    assert not any(info[k] for k in ("unexpected_keys","mismatched_keys","error_msgs")),info
    assert set(info["missing_keys"])<={"wav2vec2.masked_spec_embed"},info
    model.eval()
    out.mkdir(parents=True,exist_ok=False)
    tokenizer=processor.tokenizer
    vocab={i:tokenizer.convert_ids_to_tokens(i) for i in range(model.config.vocab_size)}
    blank=model.config.pad_token_id
    stride,field=1,1
    for kernel,step in zip(model.config.conv_kernel,model.config.conv_stride,strict=True):
        field+=(kernel-1)*stride
        stride*=step
    rows=[];arrays={}
    mask_probe=None
    for entry in read(SAMPLES/"samples.json")["rows"]:
        for condition in ("original","resampled","relabelled","silence"):
            meta=entry["audio"]["original" if condition=="silence" else condition]
            path=SAMPLES/meta["file"]
            assert hashlib.sha256(path.read_bytes()).hexdigest()==meta["sha256"]
            raw=subprocess.check_output(["ffmpeg","-nostdin","-threads","0","-v","error","-i",str(path),"-f","s16le","-ac","1","-acodec","pcm_s16le","-ar","16000","pipe:1"])
            audio=np.frombuffer(raw,dtype="<i2").astype(np.float32)/32768.
            if condition=="silence":audio.fill(0)
            x=processor(audio,sampling_rate=16000,return_tensors="pt")
            logits=model(**x).logits[0].float()
            if not rows and "wav2vec2.masked_spec_embed" in info["missing_keys"]:
                parameter=model.wav2vec2.masked_spec_embed
                previous=parameter.clone()
                try:
                    parameter.fill_(123)
                    mask_probe=float((model(**x).logits[0]-logits).abs().max())
                    assert mask_probe==0
                finally:
                    parameter.copy_(previous)
            assert logits.shape==((len(audio)-field)//stride+1,len(vocab)) and torch.isfinite(logits).all()
            ids=logits.argmax(-1).tolist()
            emitted=collapse(ids,blank)
            text=tokenizer.decode(ids,group_tokens=True)
            assert tokenizer.decode(emitted,group_tokens=False)==text
            gold="" if condition=="silence" else entry["reference"]
            target=tokenizer.encode(gold,add_special_tokens=False)
            assert blank not in target and tokenizer.unk_token_id not in target
            loss=torch.nn.functional.ctc_loss(logits.log_softmax(-1)[:,None,:],torch.tensor(target,dtype=torch.long),
                [len(ids)],[len(target)],blank=blank,reduction="sum",zero_infinity=False).item()
            emission=[]
            for i,token in enumerate(ids):
                if token==blank:continue
                if i==0 or token!=ids[i-1]:emission.append(dict(token=token,label=vocab[token],start_frame=i,end_frame=i+1))
                else:emission[-1]["end_frame"]=i+1
            assert tuple(r["token"] for r in emission)==emitted
            key=entry["id"]+"-"+condition
            arrays[key]=logits.numpy()
            rows.append(dict(id=entry["id"],condition=condition,samples=len(audio),float32_sha256=hashlib.sha256(audio.tobytes()).hexdigest(),
                frames=len(ids),blank_frames=ids.count(blank),emission=emission,text=text,reference=gold,target_ids=target,
                reference_ctc_nll=loss,word_alignment=align_units(gold.split(),text.split())))
    np.savez_compressed(out/"logits.npz",**arrays)
    report=dict(model=spec["model"],revision=spec["revision"],device="CPU FP32, SDPA, four threads",torch=torch.__version__,
                blank=blank,vocab=vocab,kernels=model.config.conv_kernel,strides=model.config.conv_stride,
                stride_samples=stride,receptive_field_samples=field,loading=info,
                first_unmasked_input_mask_embedding_perturbation_max_abs=mask_probe,rows=rows)
    (out/"ctc.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
    print("CTC cases:",len(rows))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("weights","out"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    run(a.weights,a.out)
