"""Cross-check three plotted points and isolate the notebook's own text utilities."""
import ast
from fractions import Fraction as F
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import systems_detached_media as cache
from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, digest

sys.path.insert(0,str(ROOT/'labs/08-gradient-regression'))
import gradient_regression as lab

REPO = 'datawhalechina/llm-universe'
PRIOR = 'b8da9e7017ed7531276d25b512ba8d102507147e181b7c4241b3b20b7842fdc6'


def gradient(src):
    lines = src.splitlines()
    assert '2kx-' in lines[23] and "g'=g-" in lines[26] and 'k=1.1' in lines[32]
    points = [(1,1),(1,2),(2,2)]
    def mse(k,pts):
        return sum((k*x-y)**2 for x,y in pts)/F(len(pts))
    def derivative(k,pts):
        return sum(2*x*(k*x-y) for x,y in pts)/F(len(pts))
    cases = []
    for pts in [[points[1]], [points[2]], points]:
        k = F(1)
        w = np.array([1.,0.])
        x,y = map(list,zip(*pts))
        loss,g = lab.regression_loss_and_gradient(w,x,y)
        estimate = lab.central_gradient(lambda t: lab.regression_loss_and_gradient(t,x,y)[0],w)
        assert abs(loss-float(mse(k,pts)))<1e-13
        exact = derivative(k,pts)
        assert abs(g[0]-float(exact))<1e-13
        np.testing.assert_allclose(g,estimate,atol=1e-9,rtol=0)
        after = k-F(1,10)*exact
        observed,_ = lab.fit(x,y,learning_rate=.1,steps=1,initial=w)
        assert abs(float(after)-observed[0])<1e-13
        # Keep the intercept fixed to match the one-parameter model in the drawing.
        updated,_ = lab.regression_loss_and_gradient([observed[0],0.],x,y)
        assert abs(updated-float(mse(after,pts)))<1e-13
        cases.append(dict(points=pts,loss=str(mse(k,pts)),derivative=str(exact),
                          next_slope=str(after),next_loss_fixed_intercept=str(mse(after,pts)),
                          central_difference=True))
    assert cases[0]['next_slope']=='6/5' and cases[0]['next_loss_fixed_intercept']=='16/25'
    assert cases[1]['derivative']=='0' and 2*1*2-2*2*2==-4
    opt = F(sum(x*y for x,y in points),sum(x*x for x,y in points))
    assert opt==F(7,6) and derivative(opt,points)==0
    return dict(cases=cases,optimum=str(opt),minimal_mse=str(mse(opt,points)),
                loss_at_caption_slope=str(mse(F(11,10),[points[1]])))


def extract(text,cell,name):
    src = ''.join(json.loads(text)['cells'][cell]['source'])
    found, = [n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name==name]
    scope = dict(re=re)
    exec(compile(ast.Module(body=[found],type_ignores=[]),name,'exec'),scope)
    return scope[name]


def chunks(source, fine):
    split = extract(source,5,'split_text')
    clean = extract(fine,24,'clean_text')
    examples = []
    tests = repeated = 0
    for size in range(1,10):
        for overlap in range(size):
            stride = size-overlap
            for n in range(41):
                tests += 1
                text = ''.join(chr(0x4e00+i) for i in range(n))
                parts = split(size,overlap,text)
                fixed = []
                for offset in range(0,n,stride):
                    fixed.append(text[offset:offset+size])
                    if offset+size>=n:
                        break
                extra = int(n>=size and overlap>0 and (n-size)%stride==0)
                assert parts==fixed+([text[-overlap:]] if extra else [])
                assert not fixed or fixed[0]+''.join(p[overlap:] for p in fixed[1:])==text
                repeated+=extra
                if size==6 and overlap==2 and n in [5,6,9,10,11]:
                    examples.append(dict(length=n,before=list(map(len,parts)),after=list(map(len,fixed))))
    assert tests==1845 and split(5,6,'ABC')==[]
    try:
        split(5,5,'ABC')
    except ValueError:
        pass
    else:
        raise AssertionError('no zero-stride error')
    assert clean('  New York\nA B')==clean('NewYorkAB')=='NewYorkAB'
    return dict(tests=tests,redundant=repeated,examples=examples,equal_overlap='ValueError',
                excessive_overlap='empty',distinct_inputs_collapse=True)


def pairs():
    u = [1,0]
    v = [0,1]
    def features(a,b):
        return a+b+[abs(x-y) for x,y in zip(a,b)]
    def cosine(a,b):
        return sum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
    assert features(u,v)!=features(v,u) and cosine(u,v)==cosine(v,u)==0
    return dict(forward=features(u,v),swapped=features(v,u),cosine=cosine(u,v))


if __name__=='__main__':
    with cache.detached():
        expected = [1327,1336,1340,1352,1353,1359,1416,1417,1419,1420,1462,1471,1475,1487,1488,1494,1551,1552,1554,1555,1559,1560,1561,1562,1563,1564,1565,1566,1567,1568,1569]
        batch = ImageBatch(__file__,'llm-deploy-parallel-20261214',PRIOR,expected,repo=REPO)
        directory = r'notebook/C7 .*/2\. 数据处理/'
        cases = gradient(batch.document(directory+r'附损失函数浅析\.md'))
        checks = chunks(batch.document(directory+r'2\.分块优化\.ipynb'),
                        batch.document(directory+r'4\.微调向量模型\.ipynb'))
        proof = dict(gradient=cases,split=checks,ordered_features=pairs(),model_calls=0,
                     cache=digest(Path(cache.__file__).read_bytes()),lab8=digest(Path(lab.__file__).read_bytes()))
        batch.finish(proof,expected_unique=18)
