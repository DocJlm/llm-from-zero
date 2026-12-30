"""Match 1612 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='58db706744324c00593c381deb90fbee81e97680'
STEM='research/first-edition-review/part16l-goals-20261230'
TESTS=["tests/adam-comparison.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/image-diffusion.test.mjs","tests/cifar-snapshots.test.mjs","tests/diffusion-previews.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from part11_proof import git
    from collections import Counter
    d=lab['cases']
    s=lab['scores']
    assert d==json.loads(files['docs/.vitepress/theme/data/image-diffusion-examples.json'])
    assert s['adam']==json.loads(files['docs/.vitepress/theme/data/adam-control.json'])
    assert [r['entries'] for r in z]==[35,155,149,11,75] and len(site['links'])==10
    assert len(lab['assets'])==238 and len(lab['external'])==11
    for k,v in lab['external'].items():assert sha(git(lab['pin'],k))==v
    assert s['example']==['809 799 True','799 789 False']
    assert s['splits']==dict(train=45128,dev=4872,test=10000) and s['calls']==4600 and len(s['frames'])==156
    root='research/first-edition-review/part16-sampler-replay-20261230'
    for i,task in enumerate(['oracle','B1','B2']):
        raw=files[root+'-'+task+'.json']
        cpu=json.loads(raw)
        assert sha(raw)==lab['cpu'][task] and cpu['driver']==sha(files[root+'.py'])
        assert cpu['released'] and not cpu['production_training'] and not cpu['pretrained_inference']
        assert cpu['archive']['sha256']==z[i]['sha256']
        if i:assert cpu['results']['control']==s['adam'][task]
        else:assert cpu['results']['output_slots']==12288
    expected={"exercise":1,"command":1,"copy":7,"chain":9,"risk":15,"bin":256,"shape":18,"sample":9,"schedule":3,"distance":9,"resource":27,"precision":6,"adam":4,"slot":76,"native":52}
    rows={r['id']:r for r in s['samples']}
    assert len(rows)==38 and sum(r['total'] for r in rows.values())==57152
    seen=set()
    images=set()
    counts=Counter()
    def close(x,y):assert math.isclose(x,y,rel_tol=0,abs_tol=1e-9),(x,y)
    for w,px,n,key,*args in site['states']:
        assert n==1612 and key in expected
        tag=args[0]
        counts[w,px,key]+=1
        if key=='exercise':assert tag==(px==17)
        elif key=='command':
            assert tag==0 and args[1] in files[next(iter(lab['pages']))].decode().replace('\r\n','\n')
        elif key=='copy':assert tag in ['forward','posterior','decoder','unet','sampler','evaluation','resources']
        elif key=='chain':
            beta,noise,y=args
            close(y,1-beta+math.sqrt(beta*(1-beta))*noise+math.sqrt(beta)/2)
            tag=(beta,noise)
        elif key=='risk':
            x,pred,risk=args
            prob=1/(1+math.exp(-40*x/9))
            close(risk,prob*((x-.8)/.6-pred)**2+(1-prob)*((x+.8)/.6-pred)**2)
            tag=(x,pred)
        elif key=='bin':
            assert tag in range(256)
            close(args[1],d['decoder_reference'][tag]['probability'])
        elif key=='shape':
            b,i,shape=args
            assert shape==[b,*d['unet']['trace'][i]['shape'][1:]]
            tag=(b,i)
        elif key=='sample':
            strategy,eta,y=args
            sigma=eta*math.sqrt(.36/.64*(1-.36/.64))
            close(y,.8*(3 if strategy=='none' else 1)+math.sqrt(.36-sigma**2)*(.5 if strategy=='recompute' else -1)+.5*sigma)
            tag=(strategy,eta)
        elif key=='schedule':
            times=d['schedules'][tag]['times']
            assert args[1:]==[len(times),times[-1]]
        elif key=='distance':
            kind,shift,gauss,empirical=args
            close(gauss,(shift-1)**2+8/7 if kind=='collapse' else shift**2)
            close(empirical,(shift-1)**2+1 if kind=='collapse' else shift**2+(kind=='moments'))
            tag=(kind,shift)
        elif key=='resource':
            name,r,m,a=args
            q=F(d['models'][name]['global_batch'],r*m)
            assert a==(int(q) if q.denominator==1 else None)
            tag=(name,r,m)
        elif key=='precision':
            assert tag in ('fp32','fp16','bf16') and type(args[1])==bool
            tag=tuple(args)
        elif key=='adam':
            task,updated,lines=args
            values=s['adam'][task]
            fields=['raw_sha256','ema_sha256','adam_sha256'] if updated else values['matching_fields']
            def show(v):return v[:12] if isinstance(v,str) else f'{v:.6f}'
            for name,line in zip(fields,lines,strict=True):
                a,b=values['correct'][name],values['reset_adam'][name]
                assert line==['相同' if a==b else '不同',show(a),show(b)] and (a!=b)==bool(updated)
            tag=(task,updated)
        elif key=='slot':
            job,i,valid,total=args
            row=rows[job]
            assert i in (0,row['slots']-1) and [valid,total]==[row['valid'],row['total']]
            tag=(job,i)
        elif key=='native':
            slot,step,mode,names=args
            for route,name in zip(['ddpm1000','ddim100','ddim50'],names,strict=True):
                t=[999,799,599,399,199,dict(ddpm1000=0,ddim100=9,ddim50=19)[route],-1][step]
                array='final' if t==-1 else mode+'_'+str(t)
                assert name==f'{route}-{slot}-{array}.png' and s['frames'][name][0]==array
                images.add((w,px,name))
            tag=(slot,step,mode)
        seen.add((w,px,key,tag))
    assert len(images)==624
    assert counts=={(w,px,key):total for w in (320,1280) for px in (17,22) for key,total in expected.items()}
    assert len(seen)==len(site['states'])==1972


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1612],TESTS,check)
