"""Compare phrase boundaries and short pauses without changing a single spoken character."""
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import synthesize as speech
from check import text_only,provenance,sha


def group(script,mode):
    # Each tuple is an independent call. A comma requests a pause from the voice.
    groups={
        'joined':[[[0,1,2,3],[4]],[[0,1,2]]],
        'brief':[[[0],[1],[2,3],[4]],[[0],[1],[2]]],
        'marked':[[[0,1],[2],[3],[4]],[[0],[1],[2]]],
        'long':[[[0,1,2,3,4]],[[0,1,2]]],
    }
    main=script['id']=='speech-main'
    by_index=groups[mode][0 if main else 1]
    parts=script['clauses']
    result=[]
    for indexes in by_index:
        characters,words=[],[]
        for i in indexes:
            txt,pronunciation=parts[i]
            pauses=set()
            if mode in ('marked','brief') and main and i in (2,3):
                pauses={0,4 if i==2 else 5}
                if mode=='marked':
                    pauses.add(1)
            elif not main and i==2 and mode in ('marked','brief','long'):
                pauses={6}
                if mode=='marked':
                    pauses.add(11)
            elif not main and i==1 and mode in ('marked','brief','long'):
                pauses={18,25}
            for j,(c,ph) in enumerate(zip(txt,pronunciation.split(),strict=True)):
                if j in pauses:
                    characters.append('，')
                    words.append('，')
                characters.append(c)
                words.append(ph)
        result.append((''.join(characters),' '.join(words)))
    return result


def trial(base,dest,mode,scale):
    assert not base.is_relative_to(speech.ROOT) and dest.parent==base and not dest.exists()
    spec=provenance(base)
    cfg=speech.read(base/'refs/voice.json')
    model=(base/'refs'/speech.MODEL).read_bytes()
    ort.set_seed(speech.SEED)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=1
    opts.inter_op_num_threads=1
    session=ort.InferenceSession(model,sess_options=opts,providers=['CPUExecutionProvider'])
    assert session.get_providers()==['CPUExecutionProvider']
    scales={'steady':[0.4,1.12,0.2],'plain':[0.5,1.,0.333],'fixed':[0.32,1.07,0.]}[scale]
    pad,gap=960,1600
    dest.mkdir()
    report=dict(spec=sha(speech.SPEC),program=sha(Path(__file__)),helper=sha(HERE/'synthesize.py'),
                audit=sha(HERE/'check.py'),preset=mode+'-'+scale,seed=speech.SEED,scales=scales,
                model=speech.digest(model),config=sha(base/'refs/voice.json'),script=spec['script_sha256'],
                environment={k:speech.version(k) for k in ['scipy','numpy','onnxruntime']},
                sample_rate=16000,pad=pad,gap=gap,results=[],manual_listen=False)
    for part,source in zip(spec['scripts'],speech.read(speech.ROOT/spec['source'])['items'],strict=True):
        phrases=group(part,mode)
        assert part['id']==source['id']
        assert text_only(''.join(s for s,_ in phrases))==text_only(source['intended_text'])
        original=[v for _,syllables in part['clauses'] for v in syllables.split() if text_only(v)]
        proposed=[v for _,syllables in phrases for v in syllables.split() if text_only(v)]
        assert original==proposed
        blocks,lines=[np.zeros(pad)],[]
        for text,pinyin in phrases:
            ids=speech.units(text,pinyin,cfg['phoneme_id_map'])
            output,=session.run(['output'],dict(input=np.array([ids],dtype=np.int64),
                                   input_lengths=np.array([len(ids)],dtype=np.int64),
                                   scales=np.array(scales,dtype=np.float32)))
            assert output.shape[:3]==(1,1,1) and np.isfinite(output).all()
            axis=output.reshape(-1).astype(np.float64)
            assert np.max(np.abs(axis))>.01
            data=resample_poly(axis,320,441)
            if lines:
                blocks.append(np.zeros(gap))
            start=sum(len(s) for s in blocks)
            lines.append(dict(text=text,ids=ids,native_samples=len(axis),start=start,end=start+len(data)))
            blocks.append(data)
        audio=np.concatenate([*blocks,np.zeros(pad)])
        pcm=np.rint(audio*(0.86*32767/np.max(np.abs(audio)))).astype('<i2')
        info=speech.encode(dest,part['id'],pcm)
        info.update(id=part['id'],clauses=lines,peak=int(np.max(np.abs(pcm))))
        report['results'].append(info)
    (dest/'generation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(dest.name,[r['samples'] for r in report['results']],flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=5:
        raise SystemExit('Expected private directory, new subdirectory, phrase mode and scale mode')
    root=Path(sys.argv[1]).resolve(strict=True)
    trial(root,(root/sys.argv[2]).resolve(),sys.argv[3],sys.argv[4])
