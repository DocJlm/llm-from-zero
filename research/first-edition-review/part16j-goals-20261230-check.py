"""Match 1610 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='81a376bc2db8284ef920fb55f266ee8f9f3b7dd2'
STEM='research/first-edition-review/part16j-goals-20261230'
TESTS=["tests/pipe-window.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/speech-generation.test.mjs","tests/speech-clock.test.mjs","tests/voice-trials.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-playback-replay-20261230'
    cpu=json.loads(files[name+'.json'])
    assert lab['cpu']==sha(files[name+'.json']) and cpu['driver']==sha(files[name+'.py'])
    assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['synthesis']
    assert all(sha(z.read('speech-generation/'+k))==v for k,v in lab['sources'].items())
    assert len(lab['sources'])==118 and len(site['links'])==4
    assert all(lab['sources'][k]==v for k,v in lab['assets'].items())
    d=lab['cases']
    assert d==json.loads(files['docs/.vitepress/theme/data/speech-generation-examples.json'])
    scores=lab['scores']
    assert (scores['requests'],scores['chunks'],scores['waves'])==(204,267,62)
    pipe=scores['pipe']
    assert pipe==json.loads(files[name+'-pipe.json']) and lab['pipe']==sha(files[name+'-pipe.json'])
    assert pipe['exact_resume'] and not pipe['ddp'] and pipe['updates']==2
    assert pipe['identity']['driver']==sha(files['labs/106-speech-generation/training_pipe.py'])
    variants={v['id']:v for s in scores['lesson'] for v in s['variants']}
    assert len(variants)==32 and len(scores['asr'])==29
    from collections import Counter
    expected=dict(exercise=1,command=1,copy=8,mean=21,history=26,duration=7,codec=18,target=12,played=32,
                  quality=6,frame=8,rank=9,pipe=3,script=1,lookup=4,variant=32,chunk=5,interrupt=1)
    seen=set()
    counts=Counter()
    for w,px,n,key,*args in site['states']:
        assert n==1610 and key in expected
        counts[w,px,key]+=1
        tag=args[0]
        if key=='exercise':assert args==[px==17]
        elif key=='command':assert tag==0 and args[1] in files[next(iter(lab['pages']))].decode().replace('\r\n','\n')
        elif key=='copy':assert tag in ('condition','history','duration','codec','playback','cancel','quality','training')
        elif key=='mean':assert tag in range(0,101,5) and abs(args[1]-4*tag*(100-tag)/10000)<1e-10
        elif key=='history':
            stop,i,value=args
            assert stop in d['stopping'] and i in range(13) and abs(value-(1-i/10)**2*14/3)<1e-10
            tag=(stop,i)
        elif key=='duration':
            ns,den,num=args
            extra=3 if any(ns) else 0
            assert den==2*(sum(ns)+extra) and num==ns[0]+162*ns[1]+4*ns[2]+2*ns[3]+(7 if extra else 0)
            tag=tuple(ns)
        elif key=='codec':
            key0,r,k=args
            lag=max(next(p['delays'] for p in d['codec']['patterns'] if p['id']==key0))
            assert r in range(5+lag) and k==max(0,r-lag)
            tag=(key0,r)
        elif key=='target':assert 0<=tag<12 and args[1]==3*(tag//3+tag%3)+tag%3
        elif key=='played':
            scene,t,nums=args
            a=d['playback'][scene]
            assert t in (0,100,110,a['config']['horizon_ms'])
            assert nums==[24*sum(max(0,min(t,e)-b) for b,e in r['content_spans_ms']) for r in a['actual']]
            tag=(scene,t)
        elif key=='quality':
            assert tag in ('row','item','planned') and args[1] in ('first','retry')
            tag=tuple(args)
        elif key=='frame':
            assert type(tag)==bool and args[1] in range(4)
            tag=tuple(args)
        elif key=='rank':
            a,b,v=args
            assert a in (0,2,8) and b in (0,6,8)
            assert (v is None if not a+b else abs(v-(2*a+4*b)/(a+b))<1e-10)
            tag=(a,b)
        elif key=='pipe':assert args[1]==['两项都计，更新一次','只计主损失，仍更新','跳过本窗'][tag]
        elif key=='script':assert tag==pipe['identity']['driver']
        elif key=='lookup':assert args[1]==[f'{t:.3f} 秒' for i,t in scores['lookup'][tag]['runs']]
        elif key=='variant':assert args[1]==variants[tag]['status']
        elif key in ('chunk','interrupt'):
            v=next(s for s in scores['lesson'] if s['id']=='T11')['variants'][0]
            if key=='chunk':assert tag in range(5) and args[1]==sum(v['chunk_samples'][:tag])
            else:assert args==[v['id'],2]
        seen.add((w,px,key,tag))
    assert len(seen)==len(site['states'])==780
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1610],TESTS,check)
