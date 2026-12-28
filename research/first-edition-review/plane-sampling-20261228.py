"""Check four fixed grid positions, greedy coverage, preference shares, PBR input and motion."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations,product
import torch
from paper_inputs_20261228 import save,digest
from selected_pages_20261228 import identity,inspect,source
from spatial_checks_20261228 import seed,component

SELF=Path(__file__).resolve()
PIN='ecbcba706b5d438b473a3f8618d079c306478ffc'


def plane():
    f=source('hunyuan-3d-paint-v1','rendering_neus/utils/renderer.py')
    text=f.read_text('utf8')
    assert "mode='bilinear', padding_mode='zeros'" in text and 'padding_mode=padding_mode, align_corners=False' in text
    field=torch.ones(1,1,2,2,dtype=torch.float64)
    xy=torch.tensor([[[[0.,0.],[.5,.5],[1.,0.],[1.,1.]]]],dtype=torch.float64)
    def sample(align):
        return torch.nn.functional.grid_sample(field,xy,mode='bilinear',padding_mode='zeros',align_corners=align).flatten().tolist()
    assert sample(False)==[1,1,.5,.25] and sample(True)==[1]*4
    return dict(script=digest(f),torch=torch.__version__,centers=sample(False),corners=sample(True))


def views():
    sets={'A':{1,2,3,4},'B':{1,2,5},'C':{3,4,6}}
    first,=[k for k,v in sets.items() if len(v)==max(map(len,sets.values()))]
    choices={a+b:len(sets[a]|sets[b]) for a,b in combinations(sets,2)}
    assert first=='A' and choices=={'AB':5,'AC':5,'BC':6}
    win,tie=7225,1948
    loss=10000-win-tie
    assert loss==827
    return dict(choices=choices,loss=loss,decisive=win/(win+loss),winLoss=win/loss,halfTies=(win+tie/2)/10000)


def material():
    full=[315984,2795,9000,1153]
    given=[233919,2191,9310,843]
    delta=[b-a for a,b in zip(full,given)]
    assert delta==[-82065,-604,310,-310]
    return dict(signedChangeInTenThousandths=delta,relative=[d/a for d,a in zip(delta,full)])


def hinge():
    # Linear equations obtained by subtracting squared radii.
    def center(a,b,c):
        def eq(p):
            return 2*(p[0]-a[0]),2*(p[1]-a[1]),sum(t*t for t in p)-sum(t*t for t in a)
        x,y,z=eq(b)
        u,v,w=eq(c)
        if x*v==u*y:return None
        return F(z*v-w*y,x*v-u*y),F(x*w-u*z,x*v-u*y)
    pts=[(2,0),(0,2),(-2,0)]
    assert center(*pts)==(0,0) and center((2,0),(1,0),(0,0)) is None
    def radii(p):return [sum((u-v)**2 for u,v in zip(p,pt)) for pt in pts]
    assert radii((1,1))==[2,2,10] and radii((0,0))==[4]*3
    cases=0
    for x,y,r in product(range(-3,4),range(-3,4),range(1,6)):
        assert center((x+r,y),(x,y+r),(x-r,y))==(x,y)
        cases+=1
    return dict(checked=cases,falseAxis=radii((1,1)),trueAxis=radii((0,0)))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    h='hunyuan-3d-primary-v1'
    s='seed-spatial-primary-v1'
    inputs=[inspect(h,'3d1-v5.pdf',{5:['120-channel triplane features']}),
            inspect(h,'3d2-v5.pdf',{7:['coverage'],8:['algorithm 1 view selection','12 as the maximum']}),
            inspect(h,'3d25-v1.pdf',{9:['72.25%', '19.48%', 'Figure 8']}),
            inspect(s,'seed3d1-v1.pdf',{16:['31.5984 0.2795 0.9000 0.1153','23.3919 0.2191 0.9310 0.0843','ground-truth multi-view']}),
            inspect(s,'seed3d2-v1.pdf',{8:['joint axis candidates']})]
    values=dict(locators=identity(),papers=inputs,plane=plane(),coverage=views(),material=material(),hinge=hinge(),
                spatial=seed(PIN,'spatial'),surface=component(PIN,'star-surface'))
    print(values['coverage'],values['surface'],values['material'])
    save(SELF,PIN,["hunyuan3d1","hunyuan3d2","hunyuan3d25","seed3d-1","seed3d-2"],values)
