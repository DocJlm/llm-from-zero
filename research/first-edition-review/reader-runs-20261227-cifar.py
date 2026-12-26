"""Lab108 offline exercise. Read the delivered arrays; never load an external checkpoint."""
from pathlib import Path
import json
import re
import sys
import subprocess
import numpy as np
from PIL import Image
from reader_copies import run,read,sha,checksum,environment,save,ROOT,HERE,PUBLIC,stable

LESSON=HERE/'part16-c-native/lesson.json'
ARTICLE=ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md'
TARGET=ROOT/'docs/.vitepress/theme/data/cifar-observations.json'
ROUTES={'ddpm1000':1000,'ddim100':100,'ddim50':50}


def pixels(x):
    return np.rint(np.clip(x[0]/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)


def identity(x):
    return sha(x.tobytes())


def check(i,root,log):
    lesson=read(LESSON)
    base=root/'cifar-native-sampling'
    samples=base/'research/first-edition-review/part16-c-native/samples'
    atlas={}
    init=[]
    for index in range(4):
        starts=set()
        first_estimates=set()
        pair=[]
        for route,count in ROUTES.items():
            row=lesson['routes'][route][index]
            path=samples/('C02-'+route)/f'slot-{index:02d}'
            report=read(path/'report.json')
            assert set(report['files'])=={'states.npz','trace.json','image.png'}
            assert all(checksum(path/name)==key for name,key in report['files'].items())
            times=list(range(999,-1,-(1000//count)))
            dest=times[1:]+[-1]
            steps=read(path/'trace.json')
            assert len(steps)==count==report['model_calls']
            assert [s['t'] for s in steps]==times and [s['target'] for s in steps]==dest
            assert report['slot']==index and row['seed']==report['seed']==119000000+index
            chosen=[999,799,599,399,199,times[-1]]
            assert row['times']==chosen
            with np.load(path/'states.npz',allow_pickle=False) as cache:
                starts.add(identity(cache['initial']))
                first_estimates.add(identity(cache['clean_999']))
                assert row['initial_sha256']==report['initial_sha256']==identity(cache['initial'])
                assert identity(cache['state_999'])==report['initial_sha256']
                assert identity(cache['final'])==report['raw_sha256']==steps[-1]['state_sha256']
                assert np.array_equal(cache['final'],cache['clean_'+str(times[-1])])
                assert set(cache.files)==set(row['frames'])|{'initial','final_rng'}
                hashes={}
                for name,info in row['frames'].items():
                    x=cache[name]
                    assert x.shape==(1,3,32,32) and x.dtype==np.float32 and np.isfinite(x).all()
                    hashes[name]=identity(x)[:12]
                    if name.startswith('state_'):
                        t=int(name.split('_')[1])
                        if t!=999:assert identity(x)==steps[dest.index(t)]['state_sha256']
                        assert identity(x)!=steps[times.index(t)]['state_sha256']
                    image=pixels(x)
                    assert identity(image)==info['pixel_sha256']
                    with Image.open(PUBLIC/'labs/cifar-chains'/info['file']) as shown:
                        assert shown.mode=='RGB' and np.array_equal(image,np.asarray(shown))
                x=cache['final']
                rgb=pixels(x)
                with Image.open(path/'image.png') as pic:
                    assert np.array_equal(rgb,np.asarray(pic))
                assert identity(rgb)==report['pixel_sha256']
                if route.startswith('ddim'):
                    pair.append((np.clip(x.astype(np.float64)/2+.5,0,1),rgb.astype(np.int32)))
                atlas.setdefault(route,[]).append(hashes)
        assert len(starts)==len(first_estimates)==1
        mean=float(np.mean(abs(pair[0][0]-pair[1][0])))
        display_sum=int(np.abs(pair[0][1]-pair[1][1]).sum())
        assert mean==lesson['display_float_mean_absolute_difference'][index]['ddim100_ddim50']
        init.append(dict(first=starts.pop(),floatDifference=mean,pixelSum=display_sum))
    assert len({r['first'] for r in init})==4
    table=dict(routes=atlas,pixelSums=[r['pixelSum'] for r in init])
    save(TARGET,table)
    code=ARTICLE.read_text('utf8').split('{#which-state}',1)[1].split('```python\n',1)[1].split('\n```',1)[0]
    result=subprocess.run([sys.executable,'-I','-B','-X','utf8','-c',code],cwd=base,capture_output=True,
                          encoding='utf8',check=True,timeout=30)
    assert result.stdout.splitlines()==['809 799 True','799 789 False']
    log.append(dict(command='image-diffusion.md#which-state',snippet=sha(code.encode()),
                    stdout=result.stdout.splitlines(),exit=0))
    return dict(arrayPrefixes=checksum(TARGET),lesson=checksum(LESSON),paired=init,
                storedStepRows=sum(ROUTES.values())*4,webFrames=sum(len(a) for v in atlas.values() for a in v),
                posterCheck='all RGB values compared',modelCallsInReview=0)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    record=run(Path(sys.argv[1]).resolve(strict=True),10,check)
    print(record['evidence'])
    save(Path(sys.argv[2]).resolve(strict=True)/'10.json',
         dict(environment=environment(),driver=checksum(Path(__file__)),row=10,record=record))
