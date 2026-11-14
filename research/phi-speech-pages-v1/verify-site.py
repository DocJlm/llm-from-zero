"""Compare the production controls and actual browser download to the CPU reference."""
import json
from pathlib import Path
import hashlib
import wave
import array
import shutil
import subprocess
import sys

from reader import HERE, ROOT, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT/'.references/phi-speech-pages'
scratch.mkdir(exist_ok=True)
family, paper, lab = 'models/microsoft-phi','papers/phi-speech-inputs','labs/audio-frame-ledger'
course = 'course/16-multimodal/speech-recognition'
options = dict(pages=[paper,lab],terms=['一段声音怎样占用文字位置','从一段录音数到输入位置'],
               scratch='.references/phi-speech-pages',downloadLabel='下载声学帧 CPU 实验包',
               widget='.frame-ledger',clipping='.frame-ledger,.frame-inputs,.frame-wave,.frame-buttons',
               linkPairs=[[course,paper],[course,lab],[family,paper],[family,lab],[paper,lab],[lab,paper]])


def browser(code,label):
    run = subprocess.run(['node',cli,'-s=phi184','run-code',code],cwd=ROOT,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:2200])
    return json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())[0]


protocol = (ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')','browser')
assert not web['errors'] and len(web['layouts'])==16 and len(web['links'])==6
assert len(web['bookmarks'])==len(web['searches'])==2
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())

sys.path.insert(0,str(ROOT/'labs/184-audio-frame-ledger'))
from run import ledger
clips={c['id']:c for c in json.loads((ROOT/'labs/184-audio-frame-ledger/clips.json').read_bytes())}
states=browser((HERE/'controls.js').read_text('utf8'),'controls')
wanted=set(clips)|{f'{hz}-{key}' for hz in (8000,16000) for key in ('first','before','after','second')}
positions=0
for state in states:
    key=state['id']
    wanted.remove(key)
    clip=clips.get(key)
    if clip:
        hz,n=clip['rate'],clip['samples']
    else:
        rate,preset=key.split('-')
        hz=int(rate)
        w,h=hz//40,hz//100
        n={'first':w,'before':w+8*h-1,'after':w+8*h,'second':hz}[preset]
    row=ledger(n,hz)
    w,h,count,slots=row['window'],row['hop'],row['frames'],row['audio_positions']
    assert state['samples']==f'{n} 个采样点，每秒 {hz} 个。每窗 {w} 点，每步 {h} 点。'
    assert state['totals']==f"完整声学帧 {count} 个，尾部剩 {row['unused_tail']} 点，预留输入位置 {slots} 个。"
    assert int(state['max'])==slots
    for g,(value,note) in zip([1]+([2] if slots>1 else [])+[slots],state['positions'],strict=True):
        first=(g-1)*8+1
        last=min(count,g*8)
        start,end=(first-1)*h,(last-1)*h+w
        assert int(value)==g
        assert note==f'第 {g} 组含声学帧 {first} 至 {last}，这些窗口合计覆盖采样点区间 [{start}, {end})。'
        positions+=1
    if clip:
        path=ROOT/'labs/114-multimodal-evidence/material-b-v1'/clip['file']
        b=path.read_bytes()
        assert b==(PUBLIC.parent/clip['file']).read_bytes()==(dist/'labs/audio-frame-ledger'/clip['file']).read_bytes()
        assert state['asset']==dict(status=200,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        with wave.open(str(path)) as f: values=array.array('h',f.readframes(f.getnframes()))
        peaks=[max(map(abs,values[i*n//96:(i+1)*n//96])) for i in range(96)]
        assert peaks==clip['peaks']
        for i,(height,marked) in enumerate(state['wave']):
            assert abs(height-max(2,100*peaks[i]/max(peaks)))<.001
            assert marked==(i*n/96<end and (i+1)*n/96>start)
        assert len(state['wave'])==96 and state['script']==clip['text']
        assert abs(state['timing']['duration']-n/hz)<.0001 and abs(state['timing']['time']-start/hz)<.002
assert not wanted
archive=scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/audio-frame-ledger'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for f in web['screenshots']: shutil.copyfile(ROOT/f,shots/Path(f).name)
result=dict(layouts=16,links=6,self_checks=6,bookmarks=2,searches=2,states=len(states),positions=positions,
            waveform_bars=192,audio_files_played=2,screenshots=len(web['screenshots']),reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
(HERE/'acceptance.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
