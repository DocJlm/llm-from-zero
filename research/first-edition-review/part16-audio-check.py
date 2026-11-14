"""Recompute the published audio and recognition tables without loading model weights."""
import argparse
import hashlib
import json
from itertools import groupby
from pathlib import Path
import sys
import wave

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REC=HERE/"part16-audio-record"
SAMPLES=ROOT/"docs/public/labs/clock-asr-samples"
sys.path.insert(0,str(ROOT/"labs/105-speech-recognition"))
from asr_metrics import align_units
from ctc_math import collapse,forward_backward,log_softmax


def read(p):return json.loads(p.read_bytes())


def write(p,d):p.write_bytes((json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())


def ids(row):return row["id"]+"/"+row["condition"]


def normalize_ctc():
    src=ROOT/".references/multimodal-audio/whisper/code/whisper"
    for r in read(ROOT/"research/manifests/multimodal-asr-whisper-code-v1.json")["files"]:
        if "/normalizers/" in r["local_path"]:
            assert hashlib.sha256((ROOT/r["local_path"]).read_bytes()).hexdigest()==r["sha256"]
    sys.path.insert(0,str(src))
    from normalizers import EnglishTextNormalizer
    normalize=EnglishTextNormalizer()
    score={}
    for r in read(REC/"ctc/ctc.json")["rows"]:
        ref,actual=normalize(r["reference"]).split(),normalize(r["text"]).split()
        score[ids(r)]=dict(reference=ref,hypothesis=actual,alignment=align_units(ref,actual))
    write(REC/"ctc/normalized.json",score)


def signals():
    report=read(REC/"signal/signal.json")
    rows={r["id"]:r for r in report["rows"]}
    with np.load(REC/"signal/activations.npz",allow_pickle=False) as z:
        assert len(rows)==13 and len(z.files)==39
        for uid,r in rows.items():
            assert z[uid+"_encoder"].shape==(r["encoder_positions"],384)
            assert z[uid+"_mel"].shape==(80,r["mel_frames"]) and z[uid+"_last"].shape==(384,)
        for pair in report["pairs"]:
            a,b=pair["left"],pair["right"]
            for uid in (a,b):
                assert hashlib.sha256((ROOT/f"docs/public/labs/104-audio/{uid}.wav").read_bytes()).hexdigest()==rows[uid]["source_sha256"]
            n=pair["positions"];m=pair["mel_frames"]
            diff=np.abs(z[a+"_encoder"][:n]-z[b+"_encoder"][:n])
            assert float(diff.max())==pair["encoder_max_abs"]
            # The stored means were reduced in FP32. Recompute with an FP64 accumulator.
            np.testing.assert_allclose(diff.mean(dtype=np.float64),pair["encoder_mean_abs"],rtol=3e-6,atol=1e-7)
            mel_diff=np.abs(z[a+"_mel"][:,:m]-z[b+"_mel"][:,:m])
            np.testing.assert_allclose(mel_diff.mean(dtype=np.float64),pair["mel_mean_abs"],rtol=3e-6,atol=1e-7)
    return report["pairs"]


def check_asr(r):
    for policy in r["scores"].values():
        assert align_units(policy["reference"],policy["hypothesis"])==policy["alignment"]
    assert r["raw"]=="".join(s["text"] for s in r["segments"]) or r["raw"].strip()=="".join(s["text"] for s in r["segments"]).strip()
    return dict(raw=r["raw"],samples=r["samples"],windows=len(r["windows"]),segments=len(r["segments"]),
                no_speech=[w["no_speech_prob"] for w in r["windows"]],
                logprob=[w["avg_logprob"] for w in r["windows"]],
                scores={k:{t:v["alignment"][t] for t in ("S","D","I","N","distance")} for k,v in r["scores"].items()})


def derive():
    signal=signals()
    samples=read(SAMPLES/"samples.json")
    whisper={ids(r):r for r in read(REC/"english-v1/asr.json")["rows"]}
    ctc=read(REC/"ctc/ctc.json")
    ctc_rows={ids(r):r for r in ctc["rows"]}
    norms=read(REC/"ctc/normalized.json")
    assert len(whisper)==20 and len(ctc_rows)==16
    utterances=[]
    with np.load(REC/"ctc/logits.npz",allow_pickle=False) as z:
        for item in samples["rows"]:
            uid=item["id"];conditions={}
            for name in ("original","resampled","relabelled","silence","silence-gated"):
                w=whisper[uid+"/"+name]
                meta=item["audio"][name if name in item["audio"] else "original"]
                path=SAMPLES/meta["file"]
                with wave.open(str(path)) as f:
                    payload=f.readframes(f.getnframes())
                    assert (f.getframerate(),f.getnframes(),f.getnchannels())==(meta["rate"],meta["samples"],1)
                    assert hashlib.sha256(payload).hexdigest()==meta["pcm_sha256"]
                assert hashlib.sha256(path.read_bytes()).hexdigest()==meta["sha256"]
                base=name if name!="silence-gated" else "silence"
                r=ctc_rows[uid+"/"+base];assert r["float32_sha256"]==w["canonical_float32_sha256"]
                logits=z[uid+"-"+base];path_ids=logits.argmax(1)
                assert len(logits)==r["frames"]==(r["samples"]-ctc["receptive_field_samples"])//ctc["stride_samples"]+1
                assert list(collapse(path_ids,ctc["blank"]))==[e["token"] for e in r["emission"]]
                runs=[];start=0
                for value,g in groupby(path_ids.tolist()):
                    end=start+sum(1 for _ in g);runs.append([start,end,ctc["vocab"][str(value)]]);start=end
                assert [(a,b,c) for a,b,c in runs if c!=ctc["vocab"][str(ctc["blank"])]]==[(e["start_frame"],e["end_frame"],e["label"]) for e in r["emission"]]
                norm=norms[ids(r)]
                assert norm["reference"]==w["scores"]["normalized"]["reference"]
                assert align_units(norm["reference"],norm["hypothesis"])==norm["alignment"]
                conditions[name]=dict(audio=meta if name in item["audio"] else None,whisper=check_asr(w),
                    ctc=dict(text=r["text"],frames=r["frames"],blanks=r["blank_frames"],runs=runs,
                             score={k:norm["alignment"][k] for k in ("S","D","I","N","distance")}))
            assert item["audio"]["original"]["pcm_sha256"]==item["audio"]["relabelled"]["pcm_sha256"]
            utterances.append(dict(id=uid,reader=item["reader"],title=item["title"],reference=item["reference"],conditions=conditions))
        # Smallest original, determined by the sample count, not by the model score.
        probe=min((r for r in ctc["rows"] if r["condition"]=="original"),key=lambda r:r["samples"])
        result=forward_backward(log_softmax(z[probe["id"]+"-original"].astype(np.float64)),probe["target_ids"])
        assert np.isclose(result["loss"],probe["reference_ctc_nll"],rtol=3e-5,atol=0.001)
        check=dict(id=probe["id"],float64_dp_loss=result["loss"],torch_float32_loss=probe["reference_ctc_nll"])
    zh=[dict(id=r["id"],condition=r["condition"],reference=r["reference"],**check_asr(r))
        for r in read(REC/"reviewed-zh-v1/asr.json")["rows"]]
    return dict(signal=signal,english=utterances,chinese=zh,ctc_check=check)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--normalize-ctc",action="store_true",help="Recompute normalizations using the pinned upstream normalizer.")
    p.add_argument("--write",action="store_true")
    a=p.parse_args()
    if a.normalize_ctc:normalize_ctc()
    data=derive()
    path=REC/"lesson.json"
    if a.write:write(path,data)
    else:
        saved=read(path)
        loss_key="float64_dp_loss"
        np.testing.assert_allclose(data["ctc_check"].pop(loss_key),saved["ctc_check"].pop(loss_key),rtol=1e-10)
        assert data==saved
    print(data["ctc_check"])
