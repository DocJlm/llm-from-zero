"""Match 1611 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='7d67172b7604d1b14f14c9ab5d2dad933c73b64c'
STEM='research/first-edition-review/part16k-goals-20261230'
TESTS=["tests/video-pairs.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/video-time.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from part11_proof import git
    from collections import Counter
    replay='research/first-edition-review/part16-time-replay-20261230'
    cpu=json.loads(files[replay+'.json'])
    assert sha(files[replay+'.json'])==lab['cpu'] and sha(files[replay+'.py'])==cpu['driver']
    assert cpu['released'] and not cpu['model_forward'] and cpu['archive']==lab['archive']
    assert len(lab['sources'])==340 and all(sha(z.read('video-time-evidence/'+k))==v for k,v in lab['sources'].items())
    assert len(lab['assets'])==7 and all(lab['sources'][k]==v for k,v in lab['assets'].items())
    assert all(sha(git(lab['pin'],k))==v for k,v in lab['external'].items())
    d=lab['cases']
    s=lab['scores']
    assert d==json.loads(files['docs/.vitepress/theme/data/video-time-examples.json'])
    assert s['config']==d['sources'][-1]['sha256']
    assert s['lesson']==json.loads(files['research/first-edition-review/part16-video-record/lesson.json'])
    assert s['pts_ms']==list(range(0,520,40))==cpu['preview']['preview']['pts_ms']
    assert s['counts']==[[900,900,300],[900,300,300],[900,0,0]]
    assert len(d['exercises'])==6 and len(d['timeline']['baselines'])==14
    assert [v['reference'] for v in s['lesson']['views']]==['B','C','C']
    assert len(site['links'])==2
    samples={(p,t,n):v for p,t,n,v in s['samples']}
    intervals={(p,ms):(f,st) for p,ms,f,st in s['probes']}
    expected={"exercise":1,"command":2,"copy":7,"frame":25,"jump":2,"clip":1,"preset":3,"slots":144,"interval":36,"empty":1,"origin":3,"clock":8,"grid":12,"mask":5,"patch":24,"budget":42,"score":3,"parser":9,"iou":6,"metric":40,"training":7}
    counts=Counter()
    unique=set()
    for w,px,n,key,*args in site['states']:
        assert n==1611
        counts[w,px,key]+=1
        tag=args[0]
        if key=='exercise':assert tag==(px==17)
        elif key=='command':
            assert tag in (0,1) and args[1] in files[next(iter(lab['pages']))].decode().replace('\r\n','\n')
        elif key=='copy':
            assert tag in ('sampling','alignment','layout','budget','denominator','metrics','training')
        elif key=='frame':
            i,j,source,center,time,ref,raw=args
            view=s['lesson']['views'][i]
            group=s['pairs'][view['id']][j//2]
            assert source==view['indices'][j] and center==group['center'] and time==view['time_strings'][j//2]
            assert ref==view['reference'] and raw==view['raw']
            tag=(i,j)
        elif key=='jump':assert args in ([0,6],[1,8])
        elif key=='clip':
            assert args==[0.52,384,256,lab['assets']['docs/public/labs/video-selection/B01-preview.mp4'],True]
        elif key in ('slots','preset'):
            if key=='slots':
                tag=tuple(args[:3])
                row=samples[tag]
                assert args[3:]==[row[k] for k in ['successes','unique_frames','unique_contents','lamp_evidence']]
            else:
                row=d['timeline']['baselines'][tag]['result']
                assert args[1:]==[row[k] for k in ['successes','unique_frames','unique_contents']]
        elif key=='interval':
            tag=tuple(args[:2])
            assert intervals[tag]==tuple(args[2:])
        elif key=='empty':assert tag is True
        elif key=='origin':assert args[1:]==[['3/25','0'],['3/25','1/20'],['1/50','0']][tag]
        elif key=='clock':
            mode,ms,diff=args
            assert F(diff)==(F(ms-950,1000) if mode=='shared' else F(1,20))
            tag=(mode,ms)
        elif key=='grid':
            assert args[2]==args[1]*(24 if tag=='timesformer' else 12)
            tag=tuple(args[:2])
        elif key=='mask':assert args[1]==8*(24*tag//100)
        elif key=='patch':assert args[1]==12*(tag//12)+2*((tag%6)//2)
        elif key=='budget':
            batch,side,num,total,size=args
            assert total==((num+1)//2)*(side//32)**2+2560 and int(size)==114688*batch*total
            tag=(batch,side,num)
        elif key=='score':assert args[1]==['1/3','1',None][tag]
        elif key=='parser':
            value=next(v['response'] for v in d['parser_observations'] if v['id']==tag).strip()
            assert args[1]==(value if value in list('ABCD') else None)
        elif key=='iou':
            a,b,iou=args
            inter=max(0,min(6000,b)-max(2000,a))
            assert (iou is None if a>=b else F(iou)==F(inter,b-a+4000-inter))
            tag=(a,b)
        elif key=='metric':
            coupled,strict,k,t,hits,suppressed_hit=args
            tag=(coupled,strict,k,t)
            assert hits==sum(v>t if strict else v>=t for v in [50,60][:k])
            assert suppressed_hit==(coupled and t>=45)
        elif key=='training':
            ns,g,next_weight=args
            tag=tuple(ns)
            if sum(ns):
                assert F(g)==F(2*sum(ns)-3*ns[2],sum(ns)) and F(next_weight)==-F(g)/10
            else:assert g is None and next_weight is None
        else:raise ValueError(key)
        unique.add((w,px,key,tag))
    assert counts=={(w,px,key):num for w in (320,1280) for px in (17,22) for key,num in expected.items()}
    assert len(unique)==len(site['states'])==1524


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1611],TESTS,check)
