import argparse,math
from common import fresh,save
from reference import quantize,window_plan,flow_grid,ar_counts,normalize_lyrics
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();checks=[]
books=[[[0.]*8]+[[.5**(layer+1) if j==i else 0. for j in range(8)] for i in range(8)] for layer in range(8)]
example=None
for seed in range(32):
    v=[((seed*17+j*11)%31)/31 for j in range(8)];r=quantize(v,books);assert max(abs(v[j]-r['reconstruction'][j]-r['residual'][j]) for j in range(8))<1e-12
    assert all(b['squared_error']<=a['squared_error']+1e-12 for a,b in zip(r['steps'],r['steps'][1:]));checks.append({'case':'handwritten-RVQ','seed':seed,'passed':True});example=example or {'input':v,**r}
windows=[]
for n in list(range(1,501))+[7500,9000]:
    r=window_plan(n);assert all(c['output_range'][1]-c['output_range'][0]==c['kept_latents'] for c in r['chunks']);assert all(a['output_range'][1]==b['output_range'][0] for a,b in zip(r['chunks'],r['chunks'][1:]));checks.append({'case':'window-crops','frames':n,'passed':True})
    if n in [1,100,199,200,201,299,300,301,7500,9000]:windows.append(r)
for steps in [1,2,3,5,20,30,50]:
    grid=flow_grid(steps);x=-2.
    for t,u in zip(grid,grid[1:]):x+=float(u-t)*5
    assert abs(x-3)<1e-12;checks.append({'case':'positive-flow','steps':steps,'passed':True})
for limit in [1,2,5]:
    for stop in [None,0,1]:
        r=ar_counts(limit,stop);assert r['emitted']==(limit if stop is None else 0);checks.append({'case':'AR-bootstrap','limit':limit,'stop':stop,'passed':True})
for text,want in [('[Verse] 删除这一句\n保留下一句','[start]\n[verse]\n保留下一句'),('[Verse]\n保留这一句','[start]\n[verse]\n保留这一句')]:assert normalize_lyrics(text)==want;checks.append({'case':'leading-tag-contract','passed':True})
negative=[]
for name,fn in [('bool-frames',lambda:window_plan(True)),('zero-frames',lambda:window_plan(0)),('too-long',lambda:window_plan(9001)),('fractional-frames',lambda:window_plan(2.5)),('bad-step',lambda:flow_grid(0)),('bool-step',lambda:flow_grid(True)),('negative-stop',lambda:ar_counts(2,-1)),('nan-vector',lambda:quantize([float('nan')]*8,books)),('missing-book',lambda:quantize([0.]*8,books[:-1])),('empty-lyrics',lambda:normalize_lyrics(''))]:
    try:fn()
    except ValueError as e:negative.append({'case':name,'rejected':True,'error':str(e)})
    else:raise AssertionError(name)
out=fresh(a.output);save(out/'results.json',{'passed':True,'checks':checks,'negative_cases':negative,'model_calls':0,'scope':'Original scalar arithmetic;handwritten codebooks containzero soresidualerror cannotincrease;fittedbooks have separately measured behavior'});save(out/'rvq-example.json',example);save(out/'window-examples.json',windows);print(len(checks),'checks',len(negative),'rejections')
