"""Match 1616 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='26767f4cbaba34376be09a8c0181109c7ca25e76'
STEM='research/first-edition-review/part16p-goals-20261230'
TESTS=["tests/video-generation.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/seed-video.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    path='research/first-edition-review/part16-motion-replay-20261230'
    cpu=json.loads(files[path+'.json'])
    assert sha(files[path+'.json'])==lab['cpu'] and sha(files[path+'.py'])==cpu['driver']
    assert cpu['released'] and cpu['model_calls']==144*32 and cpu['training_updates']==0
    assert cpu['bytes_compared']==15925248 and len(cpu['outputs'])==144
    assert [a['entries'] for a in z]==[20,182] and len(lab['assets'])==151
    assert lab['coverage']==[0,1152] and lab['areas']==[1,15] and lab['groups']==7
    assert lab['seed']['passed'] and lab['seed']['groups']==11 and lab['seed']['published_numeric_cells']==2008
    root='docs/public/labs/video-motion/'
    index=json.loads(files[root+'index.json'])
    for name,clip in cpu['outputs'].items():
        assert not clip['success'] and clip['valid']==0 and clip['steps']==32
        assert clip['sha256']==index['clips'][name]['sha256']==sha(files[root+name+'.rgb'])
    cases=lab['scores']['example']
    expected=dict(exercise=1,command=3,copy=6,joint=10,clocks=12,cost=9,latent=24,condition=6,denominator=8,split=81,motion=648,play=1)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1616
        counts[w,px,key]+=1
        if key=='motion':
            name,t,n,f,area,*actual=args
            assert area==60 and 0<=f<=8
            ids=[f"{arch}-{t}-{n}-{index['group']}_{name}" for arch in ('independent','coupled')]
            assert actual==([index['clips'][v]['frames'][f-1]['area'] for v in ids] if f else [60,60])
        elif key=='split':
            i,j,equal=args
            assert equal==(i+j==8)==(cases[0]['frame_sha256'][i]==cases[1]['frame_sha256'][j])
        elif key=='joint':
            mode,p,valid=args
            assert abs(valid-(1 if mode=='shared' else p**4+(1-p)**4))<1e-11
        elif key=='cost':
            f,n,full,both=args
            assert full==(f*n)**2 and both==f*n*(f+n)
        elif key=='latent':
            n,a,b,c,frames=args
            assert frames==9+(n-3)//2*(5 if c else 8)
        elif key=='play':assert args==[8,1]
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==3236 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1616],TESTS,check)
