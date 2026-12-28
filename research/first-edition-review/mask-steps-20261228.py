"""Recheck masked block sampling, shifts in RoPE and two-layer visibility."""
from fractions import Fraction as F
from itertools import product
from math import cos,sin,pi,isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from paper_inputs_20261228 import ROOT,save,digest,blob,read
import lab_archive_20261228 as z
from selected_pages_20261228 import inspect,identity

PIN='6dd4555addba0aca41784b24ce72b944dbd96860'
HERE=Path(__file__).resolve()


def masks():
    lab='52-diffusion-language/stable-block-companion-v1'
    with TemporaryDirectory(prefix='blocks-') as tmp:
        folder=Path(tmp).resolve()
        archive=z.extract(folder,lab,'stable-diffcoder/stable-block-companion-v1.zip')
        assert archive['archive']==z.sha(blob(PIN,'docs/public/'+archive['path']))
        z.call(folder,'test_cases.py',stdlib=True)
        z.call(folder,'run.py','--out','results/my-run',stdlib=True)
        z.call(folder,'verify_saved.py','results/my-run',stdlib=True)
        out=folder/'results/my-run'
        original=ROOT/'labs'/lab/'results/reference-v1'
        files={k.name:digest(k) for k in out.iterdir()}
        assert len(files)==4 and all(digest(original/k)==v for k,v in files.items())
        rows=read(out/'mask-cases.json')
        assert sum(len(row['states']) for row in rows)==4140
        assert len(read(out/'cache-cases.json'))==27
    assert not Path(tmp).exists()
    checked=0
    for b,p in product((2,4,8),('1/8','1/4','1/2','1')):
        t=max(F(p),F(1,b))
        atoms={''.join(bits):t**bits.count('1')*(1-t)**bits.count('0') for bits in product('01',repeat=b)}
        empty=atoms.pop('0'*b)
        retry={k:v/(1-empty) for k,v in atoms.items()}
        fallback={k:v+(empty/b if k.count('1')==1 else 0) for k,v in atoms.items()}
        assert sum(retry.values())==sum(fallback.values())==1
        row,=[r for r in rows if r['block']==b and r['probability']==p and r['policy']=='nonempty']
        assert all(v==F(row['states'][k]) for k,v in fallback.items())
        for k,val in atoms.items():
            assert val+empty*retry[k]==retry[k]
            checked+=1
        if (b,p)==(4,'1/4'):
            cases=[[str(table['1000']),str(table['1100']),str(table['1000']/table['1100'])]
                   for table in (atoms,retry,fallback)]
            assert cases==[['27/256','9/256','3'],['27/175','9/175','3'],['189/1024','9/256','21/4']]
            assert sum(v*k.count('1') for k,v in retry.items())==F(256,175)
            assert sum(v*k.count('1') for k,v in fallback.items())==F(337,256)
    return dict(archive=archive,files=files,released=True,checked=checked,cases=cases)


def shifts():
    def rotation(x,y,a):
        return (x*cos(a)-y*sin(a),x*sin(a)+y*cos(a))
    def dot(x,y):return sum(i*j for i,j in zip(x,y))
    def r(x):return rotation(1,0,x*pi/4)
    tests=0
    for x,y,a,b,shift in product(((1,0),(0,1),(3,-2)),((1,0),(1,2)),range(9),range(9),range(-3,4)):
        q,k=rotation(*x,a*pi/4),rotation(*y,b*pi/4)
        assert isclose(dot(q,k),dot(rotation(*q,shift*pi/4),rotation(*k,shift*pi/4)),abs_tol=1e-12)
        tests+=1
    values=[dot(r(2),r(4)),dot(r(4),r(6)),dot(r(2),r(0)),dot(r(4),r(0))]
    assert all(isclose(x,y,abs_tol=1e-12) for x,y in zip(values,(0,0,0,-1)))
    return dict(trials=tests,values=values)


def paths():
    # The rows and columns here are whole segments, not individual patches.
    source=blob(PIN,'docs/zh-cn/papers/hunyuan-image30.md').decode()
    grid=[[int(e) for e in s.strip('|').split('|')[1:]] for s in source.splitlines()
          if s.startswith(('| T0 | 1','| G1 | 1','| C1 | 1','| T1 | 1','| G2 | 1'))]
    assert grid==[[int(c<=r and (r<2 or c!=1)) for c in range(5)] for r in range(5)]
    pairs=[]
    for c,t in product(range(2),repeat=2):
        mask=[row[:] for row in grid]
        mask[2][1],mask[3][1]=c,t
        def step(x):return [sum(v*i for v,i in zip(x,row))/sum(row) for row in mask]
        values=[F(0),F(1),F(0),F(0),F(0)]
        after=step(values)
        assert after[4]==0 and step(after)[4]==(F(c,3)+F(t,4))/4
        pairs.append(str(step(after)[4]))
    assert pairs==['0','1/16','1/12','7/48']
    return dict(signal=pairs)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    sources=[inspect('stable-diffcoder-primary-v1','stable-v2.pdf',{9:['fallback rule','uniformly sample one position']}),
             inspect('hunyuan-image-primary-v1','dit-v1.pdf',{7:['rotary'],8:['centralized interpolative positional encoding']}),
             inspect('hunyuan-image-primary-v1','image30-v3.pdf',{7:['figure 4','subsequent tokens']})]
    checks=dict(locators=identity(),archives=digest(Path(z.__file__)),sources=sources,masks=masks(),shifts=shifts(),paths=paths())
    save(HERE,PIN,['stable-diffcoder','hunyuan-dit','hunyuan-image30'],checks)
    print(checks['masks']['checked'],checks['shifts'],checks['paths'])
