"""Independently enumerate full windows and groups; exercise headers and the CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from run import ledger

checked=[]
for rate in (8000,16000):
    w,s=rate//40,rate//100
    for k in (0,1,7,8,9,15,16,97):
        for tail in (0,1,s-1):
            n=w+k*s+tail
            row=ledger(n,rate)
            starts=[t for t in range(0,n,s) if t+w<=n]
            assert row['frames']==len(starts) and row['final_frame']==[starts[-1],starts[-1]+w]
            assert row['unused_tail']==tail and row['audio_positions']==len(starts[::8])
            checked.append(row)
    try:
        ledger(w-1,rate)
    except ValueError: pass
    else: raise AssertionError('short clip accepted')
with tempfile.TemporaryDirectory() as name:
    for channels in (1,2):
        path=Path(name)/f'{channels}.wav'
        with wave.open(str(path),'wb') as dest:
            dest.setparams((channels,2,16000,0,'NONE','not compressed'))
            dest.writeframes(bytes(2*channels*1680))
        output=subprocess.check_output([sys.executable,'-B',str(Path(__file__).with_name('run.py')),'--wav',str(path)])
        assert json.loads(output)==ledger(1680,16000)
from boundary import catalog, files

a, b = catalog()
assert (a['samples'], b['samples']) == (15759, 15760)
assert a['peaks'] == b['peaks'] and len(a['peaks']) == 96
with tempfile.TemporaryDirectory() as folder:
    pcm = []
    for (name, generated), entry, target in zip(files(), (a, b), ((96, 12, 159), (97, 13, 0)), strict=True):
        bundled = Path(__file__).with_name(name)
        if bundled.is_file():
            assert bundled.read_bytes() == generated
        path = Path(folder) / name
        path.write_bytes(generated)
        with wave.open(str(path)) as f:
            assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (16000, 1, 2)
            assert f.getnframes() == entry['samples']
            pcm.append(f.readframes(f.getnframes()))
        output = subprocess.check_output([sys.executable, '-B', str(Path(__file__).with_name('run.py')), '--wav', str(path)])
        row = json.loads(output)
        assert (row['frames'], row['audio_positions'], row['unused_tail']) == target
    assert pcm[1] == pcm[0] + b'\x00\x00'
    assert any(pcm[0])
assert json.loads(Path(__file__).with_name('clips.json').read_bytes()) == [a, b]
print(json.dumps(dict(cases=len(checked),pcm16_channels=[1,2],short_inputs_rejected=2,
                      matching_prefix_samples=15759,added_sample=0,positions=[12,13])))
