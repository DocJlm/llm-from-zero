"""Synthesize two original Mandarin examples using only explicit pinyin and a verified ONNX file.
No existing waveform is an input. Always use a new output directory outside the project.
"""
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import json
import re
import sys
import wave

import numpy as np
import onnxruntime as ort
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SPEC=HERE/'sources.json'
MODEL='zh_CN-chaowen-medium.onnx'
SEED=20261226
GAP=1600
PAD=960


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def units(text,syllables,table):
    ids=[1]
    consonants='zh ch sh b p m f d t n l g k h j q x r z c s y w'.split()
    for char,syl in zip(text,syllables.split(),strict=True):
        if char in '。，；':
            assert syl==char
            parts=[char]
        else:
            assert re.fullmatch('[a-z]+[1-5]',syl)
            initial=next((k for k in consonants if syl.startswith(k)),'')
            final=syl[len(initial):-1]
            assert final and final[0] in 'aeiouv' and final in table
            parts=[initial or 'Ø',final,syl[-1]]
        for part in parts:
            index,=table[part]
            assert 3<=index<=72
            ids.append(index)
        ids.append(0)
    return ids+[2]


def encode(folder,label,data):
    assert data.ndim==1 and data.size>400
    path=folder/(label+'.wav')
    with path.open('xb') as f:
        with wave.open(f,'wb') as z:
            z.setparams((1,2,16000,0,'NONE','not compressed'))
            z.writeframes(data.tobytes())
    with wave.open(str(path),'rb') as z:
        assert z.getparams()[:4]==(1,2,16000,data.size)
        assert z.readframes(z.getnframes())==data.tobytes()
    return dict(name=path.name,samples=int(data.size),bytes=path.stat().st_size,sha256=digest(path.read_bytes()))


def make(work,target,setting):
    assert not work.is_relative_to(ROOT) and not target.is_relative_to(ROOT)
    assert target.parent==work and not target.exists()
    cfg=read(SPEC)
    text=(ROOT/cfg['source']).read_bytes()
    assert digest(text)==cfg['script_sha256']
    refs=work/'refs'
    model=(refs/MODEL).read_bytes()
    config=(refs/'voice.json').read_bytes()
    assert digest(model)==cfg['assets'][MODEL] and digest(config)==cfg['assets']['voice.json']
    info=json.loads(config)
    assert info['audio']['sample_rate']==22050 and info['phoneme_type']=='pinyin'
    assert info['num_speakers']==1 and info['num_symbols']==256
    table=info['phoneme_id_map']
    assert {v[0] for v in table.values()}==set(range(73))
    assert [table[t] for t in ('_','^','$')]==[[0],[1],[2]]
    original=json.loads(text)['items']
    ort.set_seed(SEED)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=1
    opts.inter_op_num_threads=1
    session=ort.InferenceSession(model,sess_options=opts,providers=['CPUExecutionProvider'])
    assert session.get_providers()==['CPUExecutionProvider']
    assert [r.name for r in session.get_inputs()]==['input','input_lengths','scales']
    assert [r.name for r in session.get_outputs()]==['output']
    settings={'default':[0.5,1.,0.333],'measured':[0.4,1.12,0.2],'even':[0.32,1.07,0.]}
    scales=settings[setting]
    assert settings['default']==[info['inference'][k] for k in ('noise_scale','length_scale','noise_w')]
    target.mkdir()
    report=dict(spec=digest(SPEC.read_bytes()),program=digest(Path(__file__).read_bytes()),seed=SEED,
                model=digest(model),config=digest(config),script=digest(text),preset=setting,scales=scales,
                environment={k:version(k) for k in ['numpy','scipy','onnxruntime']},
                sample_rate=16000,pad=PAD,gap=GAP,results=[],manual_listen=False)
    for entry,item in zip(cfg['scripts'],original,strict=True):
        label=entry['id']
        assert label==item['id'] and label in ('speech-main','speech-correction')
        assert ''.join(row[0] for row in entry['clauses'])==item['intended_text']
        blocks,locations=[np.zeros(PAD)], []
        for phrase,pronunciation in entry['clauses']:
            ids=units(phrase,pronunciation,table)
            feed={'input':np.array([ids],dtype=np.int64),'input_lengths':np.array([len(ids)],dtype=np.int64),
                  'scales':np.array(scales,dtype=np.float32)}
            output,=session.run(['output'],feed)
            assert output.ndim==4 and output.shape[:3]==(1,1,1)
            signal=output.reshape(-1).astype(np.float64)
            assert np.isfinite(signal).all() and np.max(np.abs(signal))>0.01
            sample=resample_poly(signal,320,441)
            assert len(sample)==(len(signal)*320+440)//441
            if locations:
                blocks.append(np.zeros(GAP))
            begin=sum(len(x) for x in blocks)
            blocks.append(sample)
            locations.append(dict(ids=ids,native_samples=len(signal),start=begin,end=begin+len(sample)))
        clip=np.concatenate([*blocks,np.zeros(PAD)])
        pcm=np.rint(clip*(0.86*32767/np.max(np.abs(clip)))).astype('<i2')
        result=encode(target,label,pcm)
        result.update(clauses=locations,peak=int(np.max(np.abs(pcm))),id=label)
        report['results'].append(result)
        print(label,len(pcm),'samples',round(len(pcm)/16000,3),'seconds',result['sha256'][:12],flush=True)
    (target/'generation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:
        raise SystemExit('Supply the private directory, new folder name and preset')
    root=Path(sys.argv[1]).resolve(strict=True)
    make(root,(root/sys.argv[2]).resolve(),sys.argv[3])
