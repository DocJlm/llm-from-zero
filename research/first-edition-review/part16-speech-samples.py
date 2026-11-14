"""Prepare four attributed LibriSpeech test-clean excerpts and two timing controls per excerpt."""
import argparse
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import wave

import numpy as np
from scipy.signal import resample_poly

MD5 = "32fa31d27d2e1cad72775fee3f4849a9"
SOURCE = "https://www.openslr.org/resources/12/test-clean.tar.gz"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
PATTERN = re.compile(r"LibriSpeech/test-clean/(\d+)/(\d+)/(\d+-\d+-\d+)\.flac")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode_wav(pcm, rate):
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((1,2,rate,0,"NONE","not compressed"))
        w.writeframes(np.asarray(pcm,dtype="<i2").tobytes())
    return buf.getvalue()


def metadata(raw):
    rows={}
    for line in raw.decode("utf8").splitlines():
        if not line.strip() or line.startswith(";"):continue
        cols=[part.strip() for part in line.split("|")]
        rows[cols[0]]=cols
    return rows


def prepare(archive,out):
    with archive.open("rb") as f:
        if hashlib.file_digest(f,"md5").hexdigest()!=MD5:raise ValueError("Unexpected test-clean archive")
    candidates=defaultdict(list)
    with tarfile.open(archive,"r|gz") as tar:
        for member in tar:
            match=PATTERN.fullmatch(member.name)
            if match and member.isfile():candidates[int(match[1])].append(member.name)
    speakers=sorted(candidates)
    ids=[speakers[i*(len(speakers)-1)//3] for i in range(4)]
    def utterance_key(name):
        return tuple(map(int,Path(name).stem.split("-")))
    chosen=[min(candidates[i],key=utterance_key) for i in ids]
    wanted=set(chosen)
    wanted.update(str(Path(p).parent/(Path(p).stem.rsplit("-",1)[0]+".trans.txt")).replace("\\","/") for p in chosen)
    wanted.update("LibriSpeech/"+n for n in ("SPEAKERS.TXT","CHAPTERS.TXT","LICENSE.TXT"))
    collected={}
    with tarfile.open(archive,"r|gz") as tar:
        for member in tar:
            if member.name in wanted:collected[member.name]=tar.extractfile(member).read()
    assert collected.keys()==wanted
    readers=metadata(collected["LibriSpeech/SPEAKERS.TXT"])
    chapters=metadata(collected["LibriSpeech/CHAPTERS.TXT"])
    out.mkdir(exist_ok=False,parents=True)
    entries=[]
    for name in chosen:
        uid=Path(name).stem
        speaker,chapter,_=uid.split("-")
        txt=name.rsplit("/",1)[0]+"/"+uid.rsplit("-",1)[0]+".trans.txt"
        lines=dict(x.split(" ",1) for x in collected[txt].decode("utf8").splitlines())
        source=collected[name]
        pcm_bytes=subprocess.run(["ffmpeg","-nostdin","-v","error","-i","pipe:0","-map","0:a:0","-ac","1",
            "-ar","16000","-f","s16le","pipe:1"],input=source,capture_output=True,check=True).stdout
        pcm=np.frombuffer(pcm_bytes,dtype="<i2")
        low=resample_poly(pcm.astype(np.float64),1,2,window=("kaiser",5.0),padtype="constant")
        low=np.clip(np.rint(low),-32768,32767).astype("<i2")
        rows={}
        for condition,rate,samples in [("original",16000,pcm),("resampled",8000,low),("relabelled",8000,pcm)]:
            raw=encode_wav(samples,rate)
            filename=uid+"-"+condition+".wav"
            (out/filename).write_bytes(raw)
            rows[condition]=dict(file=filename,rate=rate,samples=len(samples),seconds=len(samples)/rate,
                                 sha256=sha(raw),pcm_sha256=sha(samples.tobytes()))
        entries.append(dict(id=uid,speaker=speaker,reader=readers[speaker][-1],chapter=chapter,
                            title=chapters[chapter][-1],source_member=name,flac_sha256=sha(source),
                            transcript_member=txt,transcript_sha256=sha(collected[txt]),reference=lines[uid],audio=rows))
    with archive.open("rb") as f: archive_sha=hashlib.file_digest(f,"sha256").hexdigest()
    report=dict(corpus="LibriSpeech ASR corpus, test-clean",url=SOURCE,archive_md5=MD5,archive_sha256=archive_sha,
                selection="Numeric speaker-ID order; indices floor(k*(N-1)/3), k=0..3. First numeric chapter/utterance per speaker. No model output used.",
                total_speakers=len(speakers),selected=ids,license=LICENSE,
                changes="FLAC decoded to 16 kHz mono PCM16 WAV; derivatives are polyphase-filtered 8 kHz with rounding or header-only 8 kHz.",
                ffmpeg=subprocess.check_output(["ffmpeg","-version"]).decode().splitlines()[0],
                rows=entries)
    (out/"samples.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    (out/"SOURCE-LICENSE.txt").write_bytes(collected["LibriSpeech/LICENSE.TXT"])
    credits=["LibriSpeech ASR corpus (SLR12) · test-clean",
             "Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur. Based on LibriVox recordings.",
             "Source: https://www.openslr.org/12/", "License: Creative Commons Attribution 4.0 International · "+LICENSE,
             "Changes: converted to WAV; resampled or changed the sample-rate header for the indicated controls."]
    credits.extend(r["id"]+" · "+r["reader"]+" · "+r["title"] for r in entries)
    (out/"CREDITS.txt").write_bytes(("\n".join(credits)+"\n").encode())
    print(ids,[r["id"] for r in entries])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    prepare(a.archive,a.out)
