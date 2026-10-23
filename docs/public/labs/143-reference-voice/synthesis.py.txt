"""Deterministic oscillator; not a learned vocoder or human voice."""
import math,struct,wave
from common import require,number
def render(features,path):
    require(bool(features) and all(len(x)==8 and all(number(v) for v in x) for x in features),'Invalid control vectors');phase=0.;samples=[];clipped=0
    for x in features:
        controls=[x[4],x[5],x[6]];bounded=[min(.7,max(0,x[4])),min(1.5,max(-1.5,x[5])),min(.6,max(0,x[6]))];clipped+=sum(a!=b for a,b in zip(controls,bounded));amp,logf,ratio=bounded;f0=220*2**logf
        for _ in range(320):
            phase+=2*math.pi*f0/8000;y=amp*(math.sin(phase)+ratio*.65*math.sin(2*phase)+ratio*.35*math.sin(3*phase))/(1+ratio);samples.append(round(y*32767))
    with wave.open(str(path),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(struct.pack('<'+'h'*len(samples),*samples))
    return {'samples':len(samples),'sample_rate':8000,'channels':1,'PCM_bits':16,'control_clips':clipped,'scope':'Original program signal;not natural speech orneural vocoder'}
