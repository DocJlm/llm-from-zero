"""Match 1306 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='3a3541d88b06b783e3c8a7bb20e01040d5c06acc'
STEM='research/first-edition-review/part13f-goals-20261230'
TESTS=["tests/quantized-output.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/integer-accumulator.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    src='labs/77-affine-quantization/'
    data=json.loads(z.read('inference-experiments/'+src+'outputs/rational-report.json'))
    old=replay['ratios']['77']
    view={k:v for k,v in data.items() if k not in old['excluded']}
    assert old['matched']==sha(json.dumps(view,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert [p['weight_mse']['exact'] for p in data['paths']]==['383/3136','195/3136']
    assert data['scalar_affine']['packed_hex']=='0146f4'
    assert lab['storage']==[26,30,8781824]
    obs=lab['observers']
    assert obs['torch']=='2.8.0+cpu' and obs['minmax'][:2]==[[.25,4],[2**-23,0]]
    assert all(math.isclose(a*127.5,b,rel_tol=1e-7) for a,b in zip(obs['channel'],[1,8],strict=True))
    assert lab['scores']['scales']==json.loads(files[src+'scale-cases.json'])
    assert [s['output'] for s in lab['cases']['2-0']['paths']]==['8','57/7']
    assert [s['output'] for s in lab['cases']['2-1']['paths']]==['-56','-56']
    assert len(site['states'])==140 and len(site['links'])==6
    seen=set()
    for w,px,n,label,*args in site['states']:
        assert n==1306
        if label=='exercise':
            assert args==[px==17]
            seen.add((w,px,label))
            continue
        key,out=args
        seen.add((w,px,label,key))
        if label=='matrix':
            i,j=map(int,key.split('-'))
            row=lab['cases'][key]
            assert out==[['全 1','首减三','新增反例'][i],f'第 {j+1} 行',str(row['input']),row['original'],
                    *[['尺度 '+p['step'],p['terms'],p['error'],p['output']] for p in row['paths']]]
            for p in row['paths']:
                assert F(sum(p['terms']),28)==F(p['error'])==F(p['output'])-F(row['original'])
        elif label=='scale':
            a=lab['scores']['scales'][key-8]
            assert a['power']==key
            for row,k in zip(out,['binary16','binary32'],strict=True):
                x=a[k]['multiplier']
                assert row==['＋∞（溢出）' if x=='inf' else str(int(x)),a[k]['codes'],a[k]['decoded'][0]]
        else:
            assert label=='sum' and out==lab['scores']['sums'][key]
            i,b,rev=map(int,key.split('-'))
            lo,hi=-2**(b-1),2**(b-1)-1
            exact=sat=0
            for j,prod,total,wrap,clip in out:
                exact+=prod
                sat=min(hi,max(lo,sat+prod))
                assert total==exact and sat==clip and lo<=wrap<=hi and (exact-wrap)%(2**b)==0
    assert len(seen)==140


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1306],TESTS,check)
