"""Transcribe the rendered Kokoro examples with a separate frozen Whisper tiny checkpoint."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"labs/105-speech-recognition"))
from asr_metrics import align_units


def main(weights,out,index,media,panel_out):
    spec=importlib.util.spec_from_file_location("reader_whisper",HERE/"part16-whisper-cpu.py")
    native=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    whisper,model,meta=native.load(weights)
    from whisper.normalizers import BasicTextNormalizer,EnglishTextNormalizer
    basic,english=BasicTextNormalizer(),EnglishTextNormalizer()
    lesson=json.loads(index.read_bytes())
    rows=[]
    for item in lesson["samples"]:
        lang=item["lang"]
        for v in item["variants"]:
            row=dict(id=v["id"],material=item["id"],speed=v["speed"],script=item["text"],language=lang,
                     synthesis_status=v["status"])
            if v["status"]=="generated":
                clip=media/v["file"]
                assert native.sha(clip.read_bytes())==v["file_sha256"]
                audio=whisper.load_audio(str(clip))
                options=dict(language="en" if lang=="en" else "zh",task="transcribe",temperature=0.0,fp16=False,
                    without_timestamps=True,sample_len=224,word_timestamps=False,condition_on_previous_text=False,
                    initial_prompt=None,compression_ratio_threshold=None,logprob_threshold=None,no_speech_threshold=None,verbose=None)
                result=model.transcribe(audio,**options)
                normalize=(lambda text:english(text).split()) if lang=="en" else (lambda text:list("".join(basic(text).split())))
                ref,hyp=normalize(item["text"]),normalize(result["text"])
                alignment=align_units(ref,hyp)
                del alignment["grid"]  # The edit script retains each decision; the dense search workspace can be regenerated.
                row.update(status="transcribed",file_sha256=v["file_sha256"],canonical_16k_sha256=native.sha(audio.tobytes()),
                           text=result["text"],reference_units=ref,hypothesis_units=hyp,alignment=alignment,
                           segments=result["segments"],options=options)
            else:row.update(status="no_waveform",text=None,alignment=None)
            rows.append(row)
            print(row["id"],row["status"],flush=True)
    report=dict(model=meta,scope="Round-trip comparison against the intended written script. No listener labels, voice similarity or MOS.",rows=rows)
    with out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")
    if panel_out:
        panel={row["id"]:dict(text=row["text"],edits=row["alignment"]["distance"],units=row["alignment"]["N"])
               for row in rows if row["status"]=="transcribed"}
        with panel_out.open("x",encoding="utf8",newline="\n") as f:
            json.dump(panel,f,ensure_ascii=False,indent=2)
            f.write("\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--index",type=Path,default=HERE/"part16-voice-record/lesson.json")
    p.add_argument("--media",type=Path,default=ROOT/"docs/public/labs/generated-speech")
    p.add_argument("--panel-out",type=Path)
    a=p.parse_args()
    main(a.weights,a.out,a.index,a.media,a.panel_out)
