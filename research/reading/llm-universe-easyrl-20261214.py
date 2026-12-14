"""Video observations, duplicate-caption proof, local ASR identity and a tiny grid check."""
from collections import deque
import json
from pathlib import Path
import subprocess
import sys

import systems_av_evidence as av
import systems_media_evidence as media
import systems_detached_media as cache

ROOT = media.ROOT
NAME = Path(__file__).stem
BASE = cache.cache_root()/'.references'/NAME
REPO = 'datawhalechina/llm-universe'
PRIOR = media.MAN/'llm-universe-interfaces-20261214.json'
CHECK = 'c30e039bfd57093f6a949325bc92d60ed07c7d332b03a2d7d140dd8f95cca24f'
ASR = 'c8aeff444f38eaf3ec754d7a96b67aec2420d6b43b6d6079f59441c85ccf7bd5'
TIMES = [112,151,158,424,428,668,683,701,703,731,795,813,821]


def transcribe():
    import numpy as np
    sys.path.insert(0,str(ROOT/'labs'/'114-multimodal-evidence'))
    import whisper_adapter_v1 as adapter
    source = ROOT/'.references'/'multimodal-audio'/'whisper'/'code'
    weight = ROOT/'.references'/'part16-audio'/'tiny.pt'
    dest = cache.cache_root()/'.references'/'llm-universe-easyrl-20261214'
    dest.mkdir(parents=True,exist_ok=True)
    with cache.detached():
        r = media.rows(media.TABLE)[1302]
        raw = media.verified(r)
        path = media.local(r)
    assert len(raw)==35738101
    waveform = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',
        '-protocol_whitelist','file,pipe','-i',str(path),'-map','0:a:0','-ac','1',
        '-ar','16000','-f','s16le','pipe:1'])
    samples = np.frombuffer(waveform,dtype='<i2').astype(np.float32)/32768.0
    engine = adapter.WhisperAdapter(source,adapter.DEFAULTS)
    data,report = engine.transcribe(samples,weight)
    segments = json.loads(data)['segments']
    assert report['asr_execution']=='returned' and segments
    target = dest/('derived-'+media.digest(data)+'.json')
    if not target.exists():
        with target.open('xb') as f:
            f.write(data)
    assert target.read_bytes()==data
    print(media.digest(waveform),len(samples),len(segments),target.name)


def stamp(ms,srt):
    minutes,rem = divmod(ms,60000)
    sec,milli = divmod(rem,1000)
    return ('00:' if srt else '')+f'{minutes:02}:{sec:02}'+(',' if srt else '.')+f'{milli:03}'


def captions(c,video):
    files = {}
    pins = {}
    for suffix in ['txt','json','srt','vtt','tsv']:
        path = video['path'][:-3]+suffix
        r = c.documents[REPO,path]
        if suffix in ['txt','json']:
            raw = c.document(REPO,path)
        else:
            assert r['reading_status']=='unrecorded'
            raw = media.verified(r)
        pins[suffix] = dict(path=path,bytes=len(raw),sha256=media.digest(raw),blob=r['blob_sha'])
        files[suffix] = raw.decode('utf-8-sig').splitlines()
    transcript = json.loads(''.join(files['json']))
    text = files['txt']
    segments = transcript['segments']
    assert len(text)==len(segments)==372
    assert transcript['text']==''.join(text)==''.join(s['text'] for s in segments)
    srt,vtt,tsv = [],['WEBVTT',''],['start\tend\ttext']
    stop = duration = 0
    for i,(s,t) in enumerate(zip(segments,text,strict=True)):
        a,b = [int(1000*s[k]) for k in ['start','end']]
        assert s['id']==i and t==s['text'] and stop<=a<b<=984851
        duration += b-a
        stop = b
        def times(format_srt):
            return stamp(a,format_srt)+' --> '+stamp(b,format_srt)
        srt.extend([str(i+1),times(True),t,''])
        vtt.extend([times(False),t,''])
        tsv.append(f'{a}\t{b}\t{t}')
    assert srt==files['srt'] and vtt==files['vtt'] and tsv==files['tsv']
    assert '48k' in text[160] and '推进' in text[57] and 'PK版' in text[313]
    assert '比尔曼' in text[264]
    assert duration==862000
    return dict(files=pins,segments=len(text),text_chars=len(transcript['text']),
                begin_ms=1000*segments[0]['start'],last_ms=stop,covered_ms=duration,
                visual_comparisons={158:57,424:160,701:264,821:313})


def cliff():
    sys.path.insert(0,str(BASE/'packages'))
    import gymnasium as gym
    import gymnasium.envs.toy_text.cliffwalking as cliff_module
    assert gym.__version__=='1.2.2'
    env = gym.make('CliffWalking-v1',is_slippery=False)
    try:
        start,_ = env.reset(seed=1303)
        assert int(start)==36
        penalty = env.step(1)
        assert penalty[:4]==(36,-100,False,False)
        env.reset(seed=1303)
        # Breadth-first search of the deterministic transition table.
        queue = deque([(36,[])])
        visited = {36}
        found = None
        while queue and found is None:
            state,actions = queue.popleft()
            for a in range(4):
                (prob,nxt,reward,terminal), = env.unwrapped.P[state][a]
                assert prob==1
                if terminal:
                    found = actions+[a]
                    break
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt,actions+[a]))
        assert found==[0]+[1]*11+[2]
        path = [36]
        rewards = []
        for j,a in enumerate(found):
            obs,r,term,trunc,_ = env.step(a)
            assert not trunc and term==(j==12)
            path.append(int(obs))
            rewards.append(int(r))
        assert path==[36,*range(24,36),47] and rewards==[-1]*13
        return dict(package=gym.__version__,env=env.spec.id,slippery=False,
                    source=media.digest(Path(cliff_module.__file__).read_bytes().replace(b'\r\n',b'\n')),
                    route=path,steps=len(found),return_sum=sum(rewards),fall_reward=int(penalty[1]))
    finally:
        env.close()


def audio(decoded):
    f = BASE/('derived-'+ASR+'.json')
    assert media.digest(f.read_bytes())==ASR
    result = media.read(f)
    segs = result['segments']
    assert len(segs)==33 and result['language']=='zh'
    assert segs[0]['start']==0 and all(s['end']==t['start'] for s,t in zip(segs,segs[1:]))
    assert abs(segs[-1]['end']-decoded['samples']/16000)<.01
    assert decoded['sha256']=='2cd6cfa04fa02612b0d0c3f6942ac9c0a70448cf6b406cfc7a19d7fe0ade5d03'
    lab = ROOT/'labs'/'114-multimodal-evidence'
    lock = media.read(lab/'whisper-model-lock-v1.json')
    return dict(derived_sha256=ASR,segments=len(segs),language=result['language'],
                end=segs[-1]['end'],model=lock['model'],weights=lock['weights'],source=lock['commit'],
                adapter=media.digest((lab/'whisper_adapter_v1.py').read_bytes()),listened=False)


def frames(r):
    inputs = []
    for sec in TIMES:
        raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',
            '-protocol_whitelist','file,pipe','-ss',str(sec),'-i',str(media.local(r)),'-an',
            '-frames:v','1','-vf','scale=1096:-2','-q:v','2','-f','image2pipe','-c:v','mjpeg','pipe:1'])
        assert raw.startswith(b'\xff\xd8')
        inputs.append(dict(second=sec,jpeg_sha256=media.digest(raw)))
    return inputs


def main():
    c = media.Corpus()
    assert media.digest(PRIOR.read_bytes())==CHECK
    before = media.read(PRIOR)['progress']
    prev = list(before['notes'])
    assert media.progress(prev,c.media)==before
    ledger = NAME+'.jsonl'
    note, = media.rows(media.D/ledger)
    assert note['row']==1303
    r = c.media[note['row']]
    assert r['repository']==REPO and not r.get('source_references')
    summary = captions(c,r)
    check = cliff()
    info = av.inspect_av(r)
    assert info['video']['frames']==29543
    inspected = frames(r)
    derived = audio(info['audio'])
    after = media.progress(prev+[ledger],c.media)
    assert after['outside']==636 and after['paths']==1470 and REPO not in after['by_repository']
    result = dict(inputs={REPO:media.tree(REPO)[0]},sources=list(c.used.values()),video=info,
                  captions=summary,asr=derived,frame_checks=inspected,thumbnail_interval_s=5,grid=check,
                  script=media.digest(Path(__file__).read_bytes()),
                  helpers={Path(m.__file__).name:media.digest(Path(m.__file__).read_bytes())
                           for m in [cache,media,av]},previous=dict(file=PRIOR.name,sha256=CHECK),progress=after)
    (media.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(NAME,after['paths'],after['outside'],len(inspected),check['steps'])


if __name__=='__main__':
    if sys.argv[1:]==['--transcribe']:
        transcribe()
    else:
        with cache.detached():
            main()
