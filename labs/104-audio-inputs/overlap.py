"""Move one of two original tones, then measure active 10 ms blocks from the WAV samples."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import groupby
import json
from math import cos, pi, sin
from pathlib import Path
from struct import iter_unpack, pack
import wave

ROOT = Path(__file__).resolve().parents[2]
AUDIO = ROOT / "docs/public/labs/study-controls"
RATE = 16000
BLOCK = RATE // 100
TOTAL = 150 * BLOCK
# Start times in 10 ms bins. The end of a block belongs to the next block.
STARTS = {"A":70, "B":40, "C":60}


def tone(hz, blocks):
    n = blocks * BLOCK
    for i in range(n):
        ramp = min(i, n-1-i, BLOCK) / BLOCK
        yield round(6500 * (0.5 - 0.5*cos(pi*ramp)) * sin(2*pi*hz*i/RATE))


def build(folder):
    folder.mkdir(exist_ok=False,parents=True)
    low = [0]*TOTAL
    low[10*BLOCK:60*BLOCK] = tone(440,50)
    low[120*BLOCK:140*BLOCK] = tone(440,20)
    high = list(tone(660,40))
    for label,start in STARTS.items():
        right = [0]*TOTAL
        right[start*BLOCK:(start+40)*BLOCK] = high
        with wave.open(str(folder/(label+".wav")),"wb") as fp:
            fp.setparams((2,2,RATE,TOTAL,"NONE","not compressed"))
            fp.writeframes(b"".join(pack("<hh",x,y) for x,y in zip(low,right,strict=True)))


def spans(samples):
    live = [any(samples[k:k+BLOCK]) for k in range(0,TOTAL,BLOCK)]
    result = []
    begin = 0
    for present,items in groupby(live):
        end = begin + len(list(items))
        if present:
            result.append([begin*10,end*10])
        begin = end
    return result,live


def read_clip(path):
    with wave.open(str(path),"rb") as fp:
        if fp.getparams()[:5] != (2,2,RATE,TOTAL,"NONE"):
            raise ValueError("use the two-channel 16 kHz PCM example")
        data = fp.readframes(TOTAL)
    if len(data) != 4*TOTAL:
        raise ValueError("truncated WAV")
    low,high = zip(*iter_unpack("<hh",data))
    a,la = spans(low)
    b,lb = spans(high)
    together = sum(x and y for x,y in zip(la,lb,strict=True))
    common = [[max(i,k),min(j,l)] for i,j in a for k,l in b if max(i,k)<min(j,l)]
    if together*10 != sum(v-u for u,v in common):
        raise ValueError("time bins disagree")
    obs = dict(clip=path.stem,low=a,high=b,both=common,ms=together*10,
               frames=together*BLOCK,sha256=sha256(path.read_bytes()).hexdigest())
    return obs,low,high


def measure(folder):
    result = []
    for key in STARTS:
        obs,low,high = read_clip(folder/(key+".wav"))
        if obs["low"] != [[100,600],[1200,1400]] or len(obs["high"]) != 1:
            raise ValueError("unexpected active intervals")
        a,b = obs["high"][0]
        core = high[a*16:b*16]
        if not result:
            reference = low,core
        if (low,core) != reference or b-a != 400:
            raise ValueError("tone content changed")
        result.append(obs)
    return result


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--make",type=Path,help="write three original signals to a new folder instead")
    options = p.parse_args()
    if options.make:
        build(options.make)
    print(json.dumps(measure(options.make or AUDIO),indent=2))
