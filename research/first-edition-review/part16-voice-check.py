"""Collect the original Lab106 plan outcomes; verify WAV hashes, chunks and rate arithmetic."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import wave

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
LAB=ROOT/"labs/106-speech-generation"
REC=HERE/"part16-voice-record"
PUBLIC=ROOT/"docs/public/labs/generated-speech"


def read(path):return json.loads(path.read_bytes())


def write(path,obj):
    path.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def digest(data):return hashlib.sha256(data).hexdigest()


def archive(run):
    plan=read(run/"run-plan.json")
    assert not plan["demo"]
    REC.mkdir(exist_ok=True,parents=True)
    trials=[read(run/(uid+".json")) for uid in plan["ids"]]
    verified = {}
    for row in trials:
        if row["status"] != "generated":
            continue
        identity = row["wav_sha256"]
        if identity not in verified:
            source = run / "waves" / (identity + ".wav")
            assert digest(source.read_bytes()) == identity
            with wave.open(str(source)) as audio:
                assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 24000)
                count = audio.getnframes()
                pcm = audio.readframes(count)
            assert len(pcm) == 2 * count
            verified[identity] = (count, digest(pcm))
        assert verified[identity] == (row["samples"], row["pcm_sha256"])
    write(REC/"trials.json",dict(plan=plan,trials=trials))
    startup={}
    for f in sorted(run.glob("*-env.json")):
        entry=read(f)
        env={k:entry.pop(k) for k in list(entry) if not k.endswith("_seconds")}
        if startup:assert env==environment
        else:environment=env
        key=f.name.removesuffix("-env.json")
        startup[key]=dict(times=entry,session=read(run/(key+"-session.json")))
    write(REC/"environment.json",environment)
    write(REC/"startup.json",startup)
    PUBLIC.mkdir(parents=True,exist_ok=True)
    for r in trials:
        if not representative(r) or r["status"]!="generated":continue
        source=run/"waves"/(r["wav_sha256"]+".wav")
        target=PUBLIC/(r["id"]+".flac")
        # Lossless transcode; canonical decoded PCM is independently checked below.
        subprocess.run(["ffmpeg","-y","-nostdin","-v","error","-i",str(source),"-map_metadata","-1","-c:a","flac",str(target)],check=True)
    credits="Kokoro v1.1-zh · Lab106 原创中英文字，预置声线 zf_001 / af_maple。\n合成设置：CPU FP32、24 kHz 单声道。仅作教材演示，所有声音为模型生成。\n固定模型卡：https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh/blob/01e7505bd6a7a2ac4975463114c3a7650a9f7218/README.md\n模型卡列出的权重许可为 Apache-2.0。此处仅分发本书文字的合成音频，不分发权重或声音向量。\n"
    (PUBLIC/"CREDITS.txt").write_bytes(credits.encode())


def representative(r):
    c=r["condition"]
    return c["phase"]=="warm" and c["repetition"]==1 and c["threads"]==1 and not (r["id"].startswith("D02") and r["material"] in {"E05","E07"})


def measurements():
    rows = read(REC / "trials.json")["trials"]
    generated = [r for r in rows if r["status"] == "generated"]
    warm = {}
    for threads in sorted({r["condition"]["threads"] for r in rows}):
        subset = [r for r in generated if r["id"].startswith("D02") and r["condition"]["phase"] == "warm"
                  and r["condition"]["threads"] == threads]
        rates = [r["model_seconds"] / r["seconds"] for r in subset]
        warm[str(threads)] = dict(requests=len(rates), minimum=min(rates), median=median(rates), maximum=max(rates))
    cold = {r["id"]:r["process_to_first_chunk_seconds"] for r in generated if r["condition"]["phase"] == "cold_process"}
    repeated = {}
    for r in generated:
        if r["condition"]["phase"] == "warm":
            key = (r["material"], r["speed"], r["condition"]["threads"])
            repeated.setdefault(key, set()).add(r["pcm_sha256"])
    return dict(attempts=len(rows), generated=len(generated), status=dict(Counter(r["status"] for r in rows)),
                distinct_waveforms=len({r["wav_sha256"] for r in generated}),
                chunks=sum(len(r["chunks"]) for r in generated), clipped_samples=sum(r["clipped_samples"] for r in generated),
                chunks_with_600_samples_per_unit=sum(c["samples"]==600*sum(c["duration_units"]) for r in generated for c in r["chunks"]),
                d02_process_to_first_chunk_seconds=cold, d02_warm_model_rtf=warm,
                warm_material_speed_thread_groups=len(repeated), groups_with_multiple_pcm_hashes=sum(len(h)>1 for h in repeated.values()),
                scope="Elapsed host timings include concurrent desktop activity. Cold starts use a fresh process with uncontrolled filesystem cache. RTF divides model time by output duration. RSS, GPU, listener and physical output latency were not measured.")


def verify_transcripts(report):
    sys.path.insert(0, str(ROOT / "labs/105-speech-recognition"))
    from asr_metrics import align_units
    all_rows = read(REC / "roundtrip.json")["rows"]
    panel = read(REC / "asr-preview.json")
    rows = {r["id"]:r for r in all_rows}
    variants = [(item, v) for item in report["samples"] for v in item["variants"]]
    assert len(rows) == len(all_rows) == len(variants) and set(rows) == {v["id"] for _,v in variants}
    expected = {}
    for item, v in variants:
        row = rows[v["id"]]
        assert (row["material"], row["script"], row["language"], row["speed"]) == (item["id"], item["text"], item["lang"], v["speed"])
        assert row["synthesis_status"] == v["status"]
        if v["status"] != "generated":
            assert row["status"] == "no_waveform" and row["text"] is None and row["alignment"] is None
            continue
        assert row["file_sha256"] == v["file_sha256"] and row["status"] == "transcribed"
        score = align_units(row["reference_units"], row["hypothesis_units"])
        del score["grid"]
        assert score == row["alignment"]
        expected[v["id"]] = dict(text=row["text"], edits=score["distance"], units=score["N"])
    assert expected == panel


def derive():
    data=read(REC/"trials.json");rows=data["trials"]
    plans=[r for r in read(LAB/"d-plan-v1.json")["trials"] if r["experiment"] in ("D02","D03")]
    assert len(plans)==len(rows)==204 and data["plan"]["ids"]==[r["id"] for r in plans]
    items={r["id"]:r for r in read(LAB/"d-materials-v1.json")["texts"]}
    assert digest((LAB/"d-plan-v1.json").read_bytes())==data["plan"]["source_plan_sha256"]
    samples={}
    stats={}
    for r,p in zip(rows,plans,strict=True):
        uid=r["material"];c=r["condition"];label=p["experiment"]
        assert uid==p["material_ids"][0] and r["id"]==p["id"] and c==p["condition"]
        stats.setdefault(label,Counter())[r["status"]]+=1
        plan=r.get("plan",{})
        if r["status"]=="generated":
            assert plan["phoneme_partition_complete"] and plan["phonemes"]=="".join(x["phonemes"] for x in plan["chunks"])
            assert r["samples"]==sum(x["samples"] for x in r["chunks"]) and r["seconds"]==r["samples"]/24000
            assert r["first_chunk_ready_seconds"]<=r["pcm_ready_seconds"]
            for m,chunk in zip(plan["chunks"],r["chunks"],strict=True):
                a,b=m["span"]
                assert m["phonemes"]==plan["phonemes"][a:b] and m["voice_row"]==b-a-1
                assert len(chunk["duration_units"])==len(m["token_ids"])==b-a+2
                assert min(chunk["duration_units"])>=1
        if not representative(r):continue
        entry=samples.setdefault(uid,dict(id=uid,text=items[uid]["text"],lang=items[uid]["language"],voice=r.get("voice"),variants=[]))
        v=dict(id=r["id"],speed=c["speed"],status=r["status"],phonemes=plan.get("phonemes",""),
               reason=plan.get("error") or r.get("error"),details=plan.get("details"))
        if r["status"]=="generated":
            f=PUBLIC/(r["id"]+".flac")
            pcm=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(f),"-f","s16le","-acodec","pcm_s16le","pipe:1"])
            assert len(pcm)==2*r["samples"] and digest(pcm)==r["pcm_sha256"]
            v.update(file=f.name,file_sha256=digest(f.read_bytes()),samples=r["samples"],seconds=r["seconds"],
                first_chunk_seconds=r["first_chunk_ready_seconds"],chunk_samples=[x["samples"] for x in r["chunks"]],
                units=sum(sum(x["duration_units"]) for x in r["chunks"]),phoneme_counts=[len(m["phonemes"]) for m in plan["chunks"]])
        entry["variants"].append(v)
    for entry in samples.values():entry["variants"].sort(key=lambda v:v["speed"])
    return dict(status=stats,sample_rate=24000,samples=[samples[k] for k in sorted(samples)])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-run",type=Path,help="Collect an actual complete D02/D03 run and export the first single-thread warm replicate.")
    a=p.parse_args()
    if a.archive_run:archive(a.archive_run)
    report=derive()
    timing=measurements()
    if a.archive_run:
        write(REC/"lesson.json",report)
        write(REC/"measurements.json",timing)
    else:
        assert report==read(REC/"lesson.json") and timing==read(REC/"measurements.json")
    if not a.archive_run or (REC/"roundtrip.json").is_file():
        verify_transcripts(report)
    print(report["status"])
