"""Bind voice provenance, fixed text and two unprompted CPU decoders to all three pilot runs."""
from pathlib import Path
from hashlib import sha1,sha256
import io
import json
import re
import sys
import wave

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LAB=ROOT/'labs/114-multimodal-evidence'
SPEC=HERE/'sources.json'


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def text_only(text):
    return re.sub('[，。；]','',text)


def provenance(work):
    spec=read(SPEC)
    refs=work/'refs'
    assert all(sha(refs/name)==digest for name,digest in spec['assets'].items())
    rows=read(refs/'weights-tree.json')
    for row in rows:
        if row['type']!='file':
            continue
        name=Path(row['path']).name
        data=(refs/('voice.json' if name.endswith('.onnx.json') else name)).read_bytes()
        assert row['size']==len(data)
        if 'lfs' in row:
            assert row['lfs']['oid']==sha256(data).hexdigest()
        else:
            assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['oid']
    card=(refs/'MODEL_CARD').read_text('utf8')
    assert 'CC0' in card and 'hifi_tts_92' in card and 'lessac' not in card.lower()
    base=(refs/'base-MODEL_CARD').read_text('utf8')
    assert all(s in base for s in ['Cori Samuel','CC BY 4.0','Trained from scratch','openslr.org/109/'])
    voices=(refs/'voice-datasets.md').read_text('utf8')
    assert 'CC0' in voices and 'zh_CN-chaowen.zip' in voices
    assert '\x60zh_CN-chaowen-medium\x60 | CC0' in (refs/'COMMERCIAL_USE.md').read_text('utf8')
    assert sha(ROOT/spec['source'])==spec['script_sha256']
    return spec


def pcm(path):
    with wave.open(io.BytesIO(path.read_bytes()),'rb') as stream:
        assert stream.getparams()[:3]==(1,2,16000)
        n=stream.getnframes()
        samples=stream.readframes(n)
        assert len(samples)==n*2
        return n,samples


def check_tiny(folder,clip):
    key=clip['id']
    proof=read(folder/'asr'/(key+'.receipt'))
    path=folder/'asr'/(key+'.json')
    assert sha(HERE/'asr.py')==proof['invocation'] and proof['adapter']==sha(LAB/'whisper_adapter_v1.py')
    assert proof['input_sha256']==clip['sha256'] and sha(path)==proof['output_sha256']
    assert proof['asr']['weight']['sha256']==read(LAB/'whisper-model-lock-v1.json')['weights']['sha256']
    assert proof['asr']['outcome']=='returned' and proof['asr']['decode_options']['initial_prompt'] is None
    assert proof['frontend']['log_mel_shape']==[80,3000+clip['samples']//160]
    return dict(text=read(path)['text'],output_sha256=sha(path),
                mel_shape=proof['frontend']['log_mel_shape'],model=proof['asr']['model'])


def identify(folder):
    result=read(folder/'sense.json')
    assert result['program']==sha(HERE/'recognize.py')
    assert result['params']['language']=='zh' and result['params']['provider']=='cpu'
    assert result['params']['use_itn'] is False
    return result


def check_clips(base,folder,program):
    spec=read(SPEC)
    gen=read(folder/'generation.json')
    assert gen['spec']==sha(SPEC) and gen['program']==sha(program)
    assert gen['script']==spec['script_sha256'] and not gen['manual_listen']
    assert gen['model']==spec['assets']['zh_CN-chaowen-medium.onnx']
    assert gen['config']==spec['assets']['voice.json']
    result=identify(folder)
    assert result['assets']==identify(base/'original')['assets']
    proof=[]
    for clip,item,voice in zip(gen['results'],read(ROOT/spec['source'])['items'],result['results'],strict=True):
        assert clip['id']==item['id'] and clip['name']==voice['clip']==item['file']
        path=folder/clip['name']
        assert sha(path)==clip['sha256']==voice['sha256']
        n,samples=pcm(path)
        assert n==clip['samples']
        prior=0
        for j,block in enumerate(clip['clauses']):
            a,b=block['start'],block['end']
            assert a-prior==(gen['gap'] if j else gen['pad']) and a<b<=n
            assert b-a==(block['native_samples']*320+440)//441
            assert not any(samples[prior*2:a*2]) and any(samples[a*2:b*2])
            prior=b
        assert n-prior==gen['pad'] and not any(samples[prior*2:])
        frames=1+(n-400)//160
        proof.append(dict(id=item['id'],sha256=clip['sha256'],samples=n,frames=frames,positions=(frames+7)//8,
                          sense=voice['text'],same_without_punctuation=voice['text']==text_only(item['intended_text']),
                          tiny=check_tiny(folder,clip)))
    return dict(generation=sha(folder/'generation.json'),preset=gen['preset'],
                scales=gen['scales'],environment=gen['environment'],clips=proof)


def run(work):
    spec=provenance(work)
    original=identify(work/'original')
    assert all(sha(work/'recognizer'/k)==v for k,v in original['assets'].items())
    review=read(LAB/'material-b-v1/material-review-v2.json')
    controls=[]
    for verified,item,recognized in zip(review['files'],read(ROOT/spec['source'])['items'],original.pop('results'),strict=True):
        path=ROOT/verified['path']
        assert verified['sha256']==sha(path)==recognized['sha256']
        assert text_only(item['intended_text'])==recognized['text']
        controls.append(dict(id=item['id'],sha256=sha(path),samples=pcm(path)[0],
                             same_without_punctuation=True,prior_listening_applies=True))
    tests={label:check_clips(work,work/label,HERE/'synthesize.py') for label in ('pilot-a','pilot-b','pilot-c')}
    old={x['sha256'] for x in controls}
    all_new={x['sha256'] for entry in tests.values() for x in entry['clips']}
    assert len(all_new)==6 and not old.intersection(all_new)
    for name in ['generation.json','speech-main.wav','speech-correction.wav']:
        assert sha(work/'pilot-b'/name)==sha(work/'pilot-b-repeat'/name)
    output=dict(spec=sha(SPEC),code={k:sha(HERE/k) for k in ['synthesize.py','asr.py','recognize.py','check.py']},
                source_review=sha(LAB/'material-b-v1/material-review-v2.json'),
                sense=original,controls=controls,runs=tests,bit_identical_repeat='pilot-b',
                new_clips_human_reviewed=0,production_audio_changed=False,uploaded=False)
    (HERE/'pilots.json').write_bytes((json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())
    print('Checked',len(all_new),'candidate WAVs, two controls and one pair repeated.')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Supply the private directory and enable assertions')
    run(Path(sys.argv[1]).resolve(strict=True))
