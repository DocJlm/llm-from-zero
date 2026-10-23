"""Deterministic feature-to-wave teaching renderer, not a learned vocoder."""
import math,struct
from common import require,number,integer
BOUNDS=((.5,.875),(0.,.75),(0.,.5),(0.,.5),(0.,.5),(0.,1.),(0.,.3),(0.,1.))
def render(features,num_samples,sampling_rate=8000):
    require(type(features) is list and features and all(type(v) is list and len(v)==8 and all(number(x) for x in v) for v in features),'Invalid features')
    require(integer(num_samples,1,128000) and sampling_rate==8000 and num_samples<=len(features)*320,'Invalid sample clock')
    clipped=[];clipping=0
    for row in features:
        values=[min(hi,max(lo,x)) for x,(lo,hi) in zip(row,BOUNDS)];clipping+=sum(a!=b for a,b in zip(row,values));clipped.append(values)
    phase=0.;pcm=bytearray()
    for i in range(num_samples):
        midi,amp,h2,h3,h4,pan,drum,_=clipped[min(len(clipped)-1,i//320)];frequency=440*2**((midi*96-69)/12);phase=(phase+2*math.pi*frequency/sampling_rate)%(2*math.pi)
        harmonics=[(1.,1),(h2,2),(h3,3),(h4,4)];denom=sum(a for a,k in harmonics if k*frequency<sampling_rate/2)
        signal=amp*sum(a*math.sin(k*phase) for a,k in harmonics if k*frequency<sampling_rate/2)/denom+drum*math.sin(2*math.pi*55*i/sampling_rate)
        signal=max(-.95,min(.95,signal));left=round(signal*math.sqrt(1-pan)*32767);right=round(signal*math.sqrt(pan)*32767);pcm.extend(struct.pack('<hh',left,right))
    return bytes(pcm),clipping
