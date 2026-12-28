"""Check temporal positions, synchronisation tolerances and two display precisions."""
from fractions import Fraction as F
from pathlib import Path
from paper_inputs_20261228 import save,read,digest
from selected_pages_20261228 import identity,inspect
from spatial_checks_20261228 import seed
import spatial_checks_20261228 as sp
SELF=Path(__file__).resolve()
PIN='8edd6dfeb908b223ac336a32a6f7f2be04cc7ab5'


def ranges():
    clips=[range(i*40,i*40+41) for i in range(3)]
    assert set.union(*(set(r) for r in clips))==set(range(121))
    assert sum(map(len,clips))==123 and set(clips[0])&set(clips[1])=={40} and set(clips[1])&set(clips[2])=={80}
    values=[]
    for parts in range(1,17):
        n=4*10*parts+1
        length=1+(n-1)//4
        split=11*parts
        assert split-length==parts-1
        if parts==3:values=[length,split,(split-length)*45*80*48*2]
    assert values==[31,33,691200]
    return values


def time():
    offsets=[s-v for s,v in zip((620,1750,2880),(500,1500,2500))]
    assert offsets==[120,250,380]
    residual=[v-sorted(offsets)[1] for v in offsets]
    scores={i:sum(abs(v-i)<=80 for v in offsets) for i in range(-500,1001)}
    # No larger shift can hit any window. Inclusive endpoints are tested.
    best=[i for i,v in scores.items() if v==max(scores.values())]
    assert best==list(range(170,201))+list(range(300,331))
    assert scores[250]==1 and scores[185]==max(scores.values())==2
    return dict(residual=residual,best=len(best),peak=scores[185])


def ratings():
    u,s,d=map(F,['0.9693','0.2178','0'])
    lower=1+2*u+s+d
    upper=2+u+s+d
    histogram=[0,307,7515,2178,0]
    assert sum(histogram)==10000
    assert [sum(histogram[i:]) for i in range(2,5)]==[9693,2178,0]
    assert F(sum(n*i for i,n in enumerate(histogram,1)),10000)==upper
    assert lower==F('3.1564') and upper==F('3.1871') and round(upper,2)==F('3.19')
    possibilities=[]
    for ones in range(308):
        if round(upper-F(ones,10000),2)==F('3.19'):possibilities.append(ones)
    assert possibilities==list(range(21))
    return dict(demo=histogram,interval=[float(lower),float(upper)],halfEvenVariants=len(possibilities))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    data=read(SELF.with_name('seedance-editions-20261228-probes.json'))
    papers=[]
    for row,name,pg,more in zip(data['originals'].values(),('seedance1-v2','seedance15-v3','seedance2-v1'),
                               (4,5,7),(['Temporally-Causal Compression'],['audio–visual synchronization'],
                                        ['96.93%','21.78%','61.66%','96.32%','9.20%'])):
        papers.append(inspect('seed-video-primary-v1',name+'.pdf',{1:[row['title']],pg:more}))
    checks=dict(papers=papers,locators=identity(),segments=ranges(),timing=time(),scores=ratings(),
                lab=seed(PIN,'video'),driver=digest(Path(sp.__file__)))
    print(checks['timing'],checks['scores'],checks['lab']['summary'])
    save(SELF,PIN,list(data['originals']),checks)
