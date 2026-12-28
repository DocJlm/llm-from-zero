"""Verify Lab106 records offline. Optionally check and export locally generated WAVs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import io
import sys
import wave

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
LAB=ROOT/"labs/106-speech-generation"
REC=HERE/"part16-voice-record"


def read(path):return json.loads(path.read_bytes())


def write(path,obj):
    path.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def digest(data):return hashlib.sha256(data).hexdigest()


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
    files = {v['id']:v['file_sha256'] for s in read(REC/'lesson.json')['samples']
             for v in s['variants'] if v['status']=='generated'}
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
            v.update(file=r["id"]+".flac",file_sha256=files[r["id"]],samples=r["samples"],seconds=r["seconds"],
                first_chunk_seconds=r["first_chunk_ready_seconds"],chunk_samples=[x["samples"] for x in r["chunks"]],
                units=sum(sum(x["duration_units"]) for x in r["chunks"]),phoneme_counts=[len(m["phonemes"]) for m in plan["chunks"]])
        entry["variants"].append(v)
    for entry in samples.values():entry["variants"].sort(key=lambda v:v["speed"])
    return dict(status=stats,sample_rate=24000,samples=[samples[k] for k in sorted(samples)])


def export_local(run, out, report):
    """Export only the reader's own representative WAVs into a new local directory."""
    import copy
    import re
    plan = read(run / 'run-plan.json')
    original = read(REC / 'trials.json')
    assert plan['source_plan_sha256'] == original['plan']['source_plan_sha256']
    expected = {row['id']: row for row in original['trials']}
    expected_ids = list(expected)
    if plan['demo']:
        expected_ids = [key for key, row in expected.items() if representative(row)
                        and key.startswith('D03') and row['material'] in ('E05', 'T09', 'T10')]
    assert plan['ids'] == expected_ids
    assert plan['sample_rate'] == 24000
    result = copy.deepcopy(report)
    result['samples'] = []
    result.pop('status')
    result['scope'] = 'Local replay only. Timing, audio and transcript may differ from the saved run.'
    exports = {}
    for sample in report['samples']:
        variants = []
        for v in sample['variants']:
            key = v['id']
            if key not in expected_ids:
                continue
            r = read(run / (key + '.json'))
            assert r['id'] == key and r['material'] == sample['id']
            assert r['condition'] == expected[key]['condition']
            assert r['status'] == v['status'] and r['speed'] == v['speed']
            assert r['voice'] == sample['voice'] and r['plan']['text'] == sample['text']
            local = dict(id=key, speed=r['speed'], status=r['status'])
            if r['status'] == 'generated':
                identity = r['wav_sha256']
                assert re.fullmatch('[0-9a-f]{64}', identity)
                path = run / 'waves' / (identity + '.wav')
                raw = path.read_bytes()
                assert digest(raw) == identity
                with wave.open(io.BytesIO(raw)) as audio:
                    assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 24000)
                    assert audio.getnframes() == r['samples']
                    pcm = audio.readframes(r['samples'])
                    assert len(pcm) == 2 * r['samples'] and digest(pcm) == r['pcm_sha256']
                chunks = [c['samples'] for c in r['chunks']]
                assert sum(chunks) == r['samples'] and r['seconds'] == r['samples'] / 24000
                name = key + '.wav'
                local.update(file=name, file_sha256=identity, samples=r['samples'], chunk_samples=chunks,
                             matches_saved_wav=identity == expected[key]['wav_sha256'])
                exports[name] = raw
            else:
                assert not r.get('wav_sha256')
            variants.append(local)
        if variants:
            result['samples'].append(dict(sample, variants=variants))
    assert len(exports) == (6 if plan['demo'] else 29)
    if out.resolve().is_relative_to((ROOT / 'docs').resolve()):
        raise ValueError('请把本地音频放在 docs 目录外。')
    out.mkdir(parents=True, exist_ok=False)
    for name, raw in exports.items():
        with (out / name).open('xb') as stream:
            stream.write(raw)
    write(out / 'local.json', result)
    print('本地 WAV', len(exports), '份。复算听写请使用', out / 'local.json')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, help='Directory from part16-voice-run.py, demo or complete')
    parser.add_argument('--export', type=Path, help='New local directory for your own WAVs')
    args = parser.parse_args()
    if bool(args.run) != bool(args.export):
        parser.error('Use --run and --export together')
    for name, checksum in (
        ('trials', 'df4793969b1a61390f57a19768e15e8d4d240d24f0993bbbf85b4bef6a400f0c'),
        ('lesson', '071cf680ba75f1baf89cab49ab537e980c1071acb03790a97a38252ddfbf0ef6'),
        ('roundtrip', '82a1005a7a19cd7417d99abd8e9d09b8d33e16eb17bf7cb3d9a3efab4a4a1823'),
    ):
        assert digest((REC / (name + '.json')).read_bytes()) == checksum, name
    report = derive()
    assert report == read(REC / 'lesson.json') and measurements() == read(REC / 'measurements.json')
    verify_transcripts(report)
    print(report['status'])
    print('核对了 204 条请求记录、29 份历史转写和 3 条未合成的课堂记录。未解码历史音频。')
    if args.run:
        export_local(args.run, args.export, report)
