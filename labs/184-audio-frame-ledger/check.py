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
print(json.dumps(dict(cases=len(checked),pcm16_channels=[1,2],short_inputs_rejected=2)))
