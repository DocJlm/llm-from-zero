"""Numerical probes for the 14 lessons. Requires the NumPy version pinned by Lab05."""
from fractions import Fraction as F
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from io import BytesIO
import itertools
import json
import math
import re
import runpy
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RAW=import_module('part03-goals-20261229-labs')
REPLAY=import_module('part03-listings')
LAYOUT={p['order']:ROOT/'docs/zh-cn'/(p['slug']+'.md')
        for p in json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
        if p['kind']=='course' and 301<=p['order']<=314}


def snapshot():
    files=[Path(__file__),Path(REPLAY.__file__),Path(RAW.__file__),*LAYOUT.values()]
    return {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in files}


def probe(folder,lesson,marker,changes=(),tail=''):
    text=LAYOUT[lesson].read_text('utf8')
    chunks=re.findall(r'^`{3}python\n(.*?)^`{3}',text,re.M|re.S)
    [source]=[s for s in chunks if marker in s]
    for old,new in changes:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    path=folder/'probe.py'
    path.write_bytes((source+'\n'+tail+'\n').encode())
    return RAW.basic.execute(folder,[path.name]).stdout.strip().splitlines()


def basics(folder):
    first=np.array([8,6,4])
    second=np.array([9,7,5])
    assert (second-first).tolist()==[1]*3 and (second[[1,0,2]]-first).tolist()==[-1,3,1]
    # Separate record order from the shape of a NumPy subtraction.
    values=np.array([8,6,4])
    pred=np.array([7,5,4])
    examples=[]
    for swap in (False,True):
        ids=[1,0,2] if swap else [0,1,2]
        actual=values[ids]
        for mode,diff in [('broadcast',pred[:,None]-actual),('position',pred-actual),('id',pred-actual[np.argsort(ids)])]:
            total=int((diff*diff).sum())
            assert total=={'broadcast':42,'position':10 if swap else 2,'id':2}[mode]
            examples.append(dict(swap=swap,mode=mode,differences=diff.tolist(),sumSquares=total))
    # 304, two possible ways of drawing exactly one of the 20 cards.
    groups=[(9,3),(2,6)]
    uniform=F(sum(a for a,_ in groups),sum(a+b for a,b in groups))
    group_first=sum(F(a,2*(a+b)) for a,b in groups)
    assert (uniform,group_first)==(F(11,20),F(1,2))
    with ZipFile(BytesIO(RAW.read_archive(RAW.deep.ZIP.relative_to(ROOT).as_posix()))) as archive:
        archive.extractall(folder)
    uniform_prior=[]
    for path in ['1101','1011']:
        row=RAW.deep.run(folder/RAW.deep.NAME,RAW.deep.BETA,path,'--alpha','1','--beta','1')
        assert row['map']=='3/4' and row['predict_one']=='2/3'
        uniform_prior.append([path,row['map'],row['predict_one']])
    scores=[]
    for change,again,expected in [(False,False,.299001),(True,False,.949674),(True,True,.299001)]:
        edits=[]
        if change: edits.append(('[0, 0, 0, 1]','[0, 0, 1, 0]'))
        if again: edits.append(('row_indices =','probabilities = probabilities[[0, 1, 3, 2]]\nrow_indices ='))
        out=probe(folder,306,'target_probabilities =',edits)
        actual=float(out[2].split()[-1])
        assert actual==expected
        scores.append(actual)
    return dict(pairing=examples,draw=[str(uniform),str(group_first)],uniformPrior=uniform_prior,losses=scores)


def regression(folder):
    assert [2*x+1 for x in [2,3]]==[5,7]
    assert [201*x+98 for x in [2,3]]==[500,701]
    out=probe(folder,308,'J = np.array')
    assert [line.split('：')[-1].strip() for line in out]==['[5. 7.]','[2. 0.]','[1. 0.]']
    out=probe(folder,309,'crossed = prediction')
    assert out==['0.0 0.0 54.75 54.75','1.9 1.05 0.1625 18.2125','0.0 6.75 9.1875 9.1875']
    for w,b in itertools.product([F(0),F(19,10),F(2)], [F(0),F(21,20),F(27,4)]):
        for x in [1,2,4,5]:
            a=w*x+b
            assert sum((a-y)**2 for y in [3,5,8,11])/4==(a-F(27,4))**2+F(147,16)
    # Fit the two objectives with independent design matrices, keeping record pairs explicit.
    x=np.array([1.,2.,4.,5.])
    y=np.array([3.,5.,8.,11.])
    fit=[]
    for xx,yy,expected in [(x,y,[1.9,1.05]),(np.repeat(x,4),np.tile(y,4),[0.,6.75])]:
        A=np.column_stack((xx,np.ones_like(xx)))
        theta,_,rank,_=np.linalg.lstsq(A,yy,rcond=None)
        assert rank==2
        np.testing.assert_allclose(theta,expected,rtol=0,atol=1e-12)
        fit.append(theta.tolist())
    return dict(table=out,leastSquares=fit)


def evaluation(folder):
    results=json.loads((HERE/'math-reader-bundle.json').read_bytes())['cases']
    for n,shared,missing,correct in [(2,['B','C'],['D1','D2'],4),(4,['B','D'],['C1','C2'],2)]:
        r=results[n-1]
        assert r['case']==n and r['shared']==shared and r['correct']==correct and r['fallback']==0
        assert [c['id'] for c in r['checks'] if not c['lookup']]==missing
    changes=[('[.8] * 10','[.6] * 5 + [1.] * 5'),('[1] * 8 + [0] * 2','[1] * 4 + [0] + [1] * 4 + [0]')]
    pooled=probe(folder,313,'from math import fsum',changes)
    split=probe(folder,313,'from math import fsum',changes+[('[0.0, 0.5, 1.0]','[0.0, 0.5, 0.9, 1.0]')])
    assert pooled==['0.0 0.5 0 None None','0.5 1.0 10 0.8 0.8']
    assert split==[pooled[0],'0.5 0.9 5 0.6 0.8','0.9 1.0 5 1.0 0.8']
    with ZipFile(BytesIO(RAW.read_archive(RAW.basic.REL))) as z:
        z.extractall(folder)
    program=folder/RAW.basic.NAME/'labs/11-regularization/regularization.py'
    result=runpy.run_path(str(program))['run_suite']()
    [run]=[r for r in result['runs'] if r['config']['name']=='early_l2_001']
    rows=[]
    for step,best,bad,mse in [(398,398,0,.004350760),(400,400,2,.004344915),(478,400,80,.008507853)]:
        r=run['history'][step]
        assert (r['step'],r['best_step'],r['bad_evaluations'])==(step,best,bad)
        assert round(r['validation_mse'],9)==mse
        assert r['patience_reference']==run['history'][398]['validation_mse']
        rows.append([step,r['validation_mse'],best,bad])
    assert result['selection']['selected_step']==400 and round(result['selection']['test_mse'],6)==.046560
    assert math.isclose(2.-.2*(.2-.25),2.01)
    return dict(splitCases=[2,4],pooled=pooled,separate=split,waiting=rows,testMSE=result['selection']['test_mse'])


def run():
    assert np.__version__=='2.5.2'
    before=snapshot()
    with TemporaryDirectory(prefix='配对 复核 ') as name:
        folder=Path(name)
        extra=dict(basic=basics(folder),regression=regression(folder),evaluation=evaluation(folder))
    assert not folder.exists()
    pages=REPLAY.replay()
    summary=[]
    for p in pages:
        text=LAYOUT[p['number']].read_text('utf8')
        assert len(p['runs'])==len(re.findall(r'^(?:`{3}|~{3})python\n',text,re.M))
        assert all(not r['stderr'] for r in p['runs'].values())
        summary.append(dict(order=p['number'],runs=len(p['runs']),matches=len(p['printed_examples']),
            outputs=[sha256(r['stdout'].encode()).hexdigest() for r in p['runs'].values()]))
    assert before==snapshot()
    print(len(pages),sum(p['runs'] for p in summary),sum(p['matches'] for p in summary),extra['evaluation'])
    return dict(python=sys.version.split()[0],numpy=np.__version__,inputs=before,pages=summary,**extra)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    report=run()
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
