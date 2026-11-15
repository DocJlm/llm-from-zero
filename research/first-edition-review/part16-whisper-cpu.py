"""Observe the pinned native Whisper tiny encoder and transcriber on CPU."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
LAB=ROOT/"labs/105-speech-recognition"
SOURCE=ROOT/".references/multimodal-audio/whisper/code"
SAMPLES=ROOT/"docs/public/labs/clock-asr-samples"
sys.path.insert(0,str(LAB))
from asr_metrics import align_units
from fetch_whisper_sources import runtime_manifest


def read(path):
    return json.loads(path.read_bytes())


def write(path,obj):
    path.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(weights):
    for r in runtime_manifest()["files"]:
        assert sha((ROOT/r["local_path"]).read_bytes())==r["sha256"],r["name"]
    spec=read(LAB/"model-plan-v1.json")["model"]
    with weights.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==spec["expected_sha256"]
    sys.path.insert(0,str(SOURCE))
    import whisper
    assert Path(whisper.__file__).resolve()==SOURCE/"whisper/__init__.py"
    torch.set_num_threads(4)
    torch.manual_seed(1609)
    model=whisper.load_model(str(weights),device="cpu").float().eval()
    dims=asdict(model.dims)
    assert all(dims[k]==v for k,v in spec["expected_dims_to_assert_after_authorized_load"].items())
    return whisper,model,dict(model="Whisper tiny multilingual",backend_revision=spec["code_commit"],
        weights_sha256=spec["expected_sha256"],dims=dims,torch=torch.__version__,numpy=np.__version__,
        device="CPU FP32, four threads",parameters=sum(p.numel() for p in model.parameters()))


@torch.inference_mode()
def signal(whisper,model,out):
    base=ROOT/"labs/104-audio-inputs/materials/reference-v1"
    arrays={}
    rows=[]
    files=read(base/"manifest.json")["files"]
    for entry in files:
        uid=entry["id"]
        path=base/(uid+".wav")
        assert sha(path.read_bytes())==entry["sha256"]
        audio=whisper.load_audio(str(path))
        mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(audio),n_mels=model.dims.n_mels)
        encoded=model.encoder(mel[None])[0]
        m=(len(audio)+159)//160
        n=(len(audio)+319)//320
        assert 0<n<=1500 and list(mel.shape)==[80,3000] and list(encoded.shape)==[1500,384]
        arrays[uid+"_mel"]=mel[:,:m].numpy()
        arrays[uid+"_encoder"]=encoded[:n].numpy()
        arrays[uid+"_last"]=encoded[-1].numpy()
        rows.append(dict(id=uid,source_sha256=sha(path.read_bytes()),samples16k=len(audio),
                         canonical_float32_sha256=sha(audio.tobytes()),mel_frames=m,encoder_positions=n,
                         mel_full_sha256=sha(mel.numpy().tobytes()),encoder_full_sha256=sha(encoded.numpy().tobytes())))
    pairs=[("tone_1k_16k","relabel_8k"),("tone_1k_16k","phase_negative"),("alias_3k_8k","alias_5k_8k"),
           ("low_then_high","high_then_low"),("stereo_opposed","mono_mean"),("silence","tone_1k_16k")]
    comparisons=[]
    for a,b in pairs:
        l,r=arrays[a+"_encoder"],arrays[b+"_encoder"]
        n=min(len(l),len(r))
        mel=min(arrays[a+"_mel"].shape[1],arrays[b+"_mel"].shape[1])
        comparisons.append(dict(left=a,right=b,positions=n,mel_frames=mel,
            mel_mean_abs=float(np.abs(arrays[a+"_mel"][:,:mel]-arrays[b+"_mel"][:,:mel]).mean()),
            encoder_mean_abs=float(np.abs(l[:n]-r[:n]).mean()),encoder_max_abs=float(np.abs(l[:n]-r[:n]).max())))
    np.savez_compressed(out/"activations.npz",**arrays)
    write(out/"signal.json",dict(rows=rows,pairs=comparisons,scope="Real full 30 s encoder. Leading centres retained by ceil(N/320); not a receptive-field mask. One final padded position also retained."))


def cases(suite,whisper,zh_root):
    if suite=="english":
        for entry in read(SAMPLES/"samples.json")["rows"]:
            for condition,meta in entry["audio"].items():
                p=SAMPLES/meta["file"]
                assert sha(p.read_bytes())==meta["sha256"]
                yield entry["id"],condition,whisper.load_audio(str(p)),entry["reference"],"en",False,False
            count=entry["audio"]["original"]["samples"]
            for gate in (False,True):
                yield entry["id"],("silence-gated" if gate else "silence"),np.zeros(count,dtype=np.float32),"","en",gate,False
    else:
        review_path=zh_root/"material-review-v2.json"
        assert sha(review_path.read_bytes())=="a144d11432ffe3515faf2f02c5a1187159beb21c0e39601e56806b8e105a48a6"
        checked=read(review_path)
        assert sha((zh_root/"speech-scripts.json").read_bytes())==checked["scripts"]["sha256"]
        parts=[]
        for item in checked["files"]:
            p=zh_root/Path(item["path"]).name
            assert sha(p.read_bytes())==item["sha256"]
            audio=whisper.load_audio(str(p));parts.append((audio,item["user_checked_text"]))
            yield item["id"],"original",audio,item["user_checked_text"],"zh",False,False
        assert len(parts)==2
        long=np.concatenate([parts[0][0],np.zeros(160000,dtype=np.float32),parts[1][0]])
        assert len(long)>480000
        for history in (False,True):
            yield "main-pause-correction","history-on" if history else "history-off",long,parts[0][1]+parts[1][1],"zh",False,history


@torch.inference_mode()
def asr(whisper,model,out,suite,zh_root):
    from whisper.normalizers import BasicTextNormalizer,EnglishTextNormalizer
    english=EnglishTextNormalizer()
    basic=BasicTextNormalizer()
    original=model.decode
    rows=[]
    for uid,condition,audio,ref,lang,gate,history in cases(suite,whisper,zh_root):
        windows=[]
        def traced(mel,opts):
            result=original(mel,opts)
            windows.append(dict(tokens=result.tokens,text=result.text,no_speech_prob=result.no_speech_prob,
                                avg_logprob=result.avg_logprob,temperature=result.temperature,
                                mel_sha256=sha(mel.detach().cpu().contiguous().numpy().tobytes())))
            return result
        model.decode=traced
        kwargs=dict(language=lang,task="transcribe",temperature=0.0,fp16=False,without_timestamps=True,
                    sample_len=224,word_timestamps=False,condition_on_previous_text=history,initial_prompt=None,
                    compression_ratio_threshold=None,logprob_threshold=-1.0 if gate else None,
                    no_speech_threshold=0.6 if gate else None,verbose=None)
        try:
            result=model.transcribe(audio,**kwargs)
        finally:
            model.decode=original
        actual=result["text"]
        assert windows and result["language"]==lang
        if lang=="en":
            policies={"raw":(ref.split(),actual.split()),"normalized":(english(ref).split(),english(actual).split())}
        else:
            policies={"raw":(list(ref),list(actual)),"normalized":(list("".join(basic(ref).split())),list("".join(basic(actual).split())))}
        scores={k:dict(reference=a,hypothesis=b,alignment=align_units(a,b)) for k,(a,b) in policies.items()}
        rows.append(dict(id=uid,condition=condition,language=lang,samples=len(audio),canonical_float32_sha256=sha(audio.tobytes()),
                         reference=ref,raw=actual,windows=windows,segments=result["segments"],policy=kwargs,scores=scores))
        print(uid,condition,len(windows),len(actual),flush=True)
    write(out/"asr.json",dict(suite=suite,rows=rows,reference_origin="LibriSpeech corpus transcript" if suite=="english" else "Lab114 previously human-reviewed whole-clip scripts; no word-time reference"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--suite",choices=["signal","english","reviewed-zh"],required=True)
    p.add_argument("--zh-root",type=Path,default=ROOT/"labs/114-multimodal-evidence/material-b-v1")
    args=p.parse_args()
    whisper,model,meta=load(args.weights)
    args.out.mkdir(parents=True,exist_ok=False)
    write(args.out/"model.json",meta)
    if args.suite=="signal":signal(whisper,model,args.out)
    else:asr(whisper,model,args.out,args.suite,args.zh_root)
