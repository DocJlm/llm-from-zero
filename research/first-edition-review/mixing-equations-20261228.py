"""Independent variance identity, a finite Sinkhorn step, and the expert-rate denominator."""
from fractions import Fraction as F
from importlib import import_module
from itertools import product,permutations
from math import sqrt,isclose
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz

from paper_inputs_20261228 import blob,save,read,digest,verified

SELF=Path(__file__).resolve()
PIN='74b3c7728eb736d265fe6f2c5cb0bc0d5f83c58b'
z=import_module('lab_archive_20261228')
MHC='d849f4709ed29bfb2751f51e24dc836403f31271d1764dddfba0768d326a75d9'
LARGE='9b877b264b2aae23c08d9be68026b7bf20728eec079935a2c35bee60a935731b'


def variance():
    n=3
    perms=list(permutations(range(n)))
    tested=0
    lossless=0
    for p,q,a in product(perms,perms,[F(0),F(1,4),F(1,2),F(3,4),F(1)]):
        m=[[a*(p[i]==j)+(1-a)*(q[i]==j) for j in range(n)] for i in range(n)]
        assert all(sum(v)==1 for v in m+list(zip(*m)))
        for x in product((-1,0,1),repeat=n):
            y=[sum(w*v for w,v in zip(row,x)) for row in m]
            loss=sum(v*v for v in x)-sum(v*v for v in y)
            dispersion=sum(w*(x[j]-y[i])**2 for i,row in enumerate(m) for j,w in enumerate(row))
            assert loss==dispersion and loss>=0
            lossless+=int(loss==0)
            tested+=1
    return dict(cases=tested,energyEqual=lossless)


def ratio():
    target=F(31,100)
    at=(16-4*target)/(4*target-1)
    assert at==F(123,2)
    values=[]
    for x in [F(1),F(4),F(16),at]:
        f=lambda scale:2/(sqrt(scale)+1/sqrt(scale))
        rate=(16+x)/(4*(1+x))
        assert isclose(f(x)/f(x/16),float(rate),rel_tol=1e-14)
        values.append(dict(x=str(x),sharedOverRouted=str(rate),routedOverShared=str(1/rate)))
    return dict(values=values,sharedExample=1e-4,routedByDivision=1e-4/float(target),routedByMultiplication=1e-4*float(target))


def replay(w):
    packs={}
    for lab,archive,prefix in [('135-mhc-mixing','mhc-mixing-v1','lab135/'),
                               ('145-expert-cache','expert-cache-v1','145-expert-cache/')]:
        info=z.extract(w/lab,lab,lab+'/'+archive+'.zip',prefix=prefix)
        assert info['archive']==z.sha(blob(PIN,'docs/public/'+info['path']))
        packs[lab]=info
    a,b=[w/key for key in packs]
    z.call(a,'run.py','--out','new',stdlib=True)
    assert digest(a/'new/results.json')==digest(a/'cpu-run-v1/results.json')
    proof=read(a/'new/results.json')
    case=proof['finite_20_iteration_counterexample']
    first=[row[0] for row in case['matrix']]
    assert isclose(sum(first)-1,case['column_error'],abs_tol=1e-15)
    assert sum(x*x for x in first)>1 and case['spectral_norm']>1
    z.call(b,'check-reference.py','--out','base',stdlib=True)
    z.call(b,'check-routing.py','--out','route',stdlib=True)
    z.call(b,'check-cache.py','--out','cache')
    cache=read(b/'cache/results.json')
    assert cache['passed'] and len(cache['checks'])==3
    for check in cache['checks']:
        assert check['restore_exact'] and check['shared_duplicate_exact']
        assert check['storage']['shared']['unique_storage_bytes']==4608
        assert check['storage']['duplicate']['unique_storage_bytes']==9216
    ids={}
    for old,new in [('reference-check-v1','base'),('routing-check-v1','route'),('cache-check-v2','cache')]:
        path=b/new/'results.json'
        assert read(path)['passed']
        ids[new]=dict(sha=digest(path),frozen=digest(b/old/'results.json'))
    return dict(packages=packs,mhcResult=digest(a/'new/results.json'),matrixChecks=proof['vector_contraction_checks'],
                finite=case,firstColumnSum=sum(first),firstColumnSquareSum=sum(x*x for x in first),
                cacheChecks=ids,cacheCases=[dict(mode=r['mode'],storage=r['storage']) for r in cache['checks']],
                calls=cache['forward_calls'],badCaches=len(cache['cache_rejections']))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with fitz.open(verified('.references/mhc-primary-v1/paper.pdf',MHC)) as d:
        assert 'spectral norm' in d[7].get_text() and '20 iterations' in d[13].get_text()
    with fitz.open(verified('.references/hunyuan-intake-v1/large/paper-v3.pdf',LARGE)) as d:
        assert '0.31' in d[5].get_text()
    with TemporaryDirectory(prefix='scale-check-') as folder:
        results=replay(Path(folder).resolve())
    assert not Path(folder).exists()
    checks=dict(archiveReader=digest(Path(z.__file__)),mhc=MHC,large=LARGE,variance=variance(),ratio=ratio(),replay=results,released=True)
    save(SELF,PIN,['mhc','hunyuan-large'],checks)
    print(checks['variance'],checks['ratio'],results['cacheChecks'])
