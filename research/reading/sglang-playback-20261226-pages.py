"""Compare four page maps with their browser captures and trace reuse using the original cell centers."""
from importlib import import_module
from pathlib import Path
from itertools import groupby
from collections import Counter
import sys

src=import_module('sglang-playback-20261226')
from part17_reader_zip import digest,read,write
from PIL import Image


def free_cells(image,dx,dy,threshold):
    # Left-to-right, top-to-bottom page numbers, starting at zero.
    return {i for i in range(120)
            if min(image.getpixel((172+dx+21*(i%20),145+dy+21*(i//20))))>threshold}


def one_map(image):
    grids=[free_cells(image,dx,dy,t) for dx in (-2,0,2) for dy in (-2,0,2) for t in (230,240)]
    assert all(g==grids[0] for g in grids)
    return grids[0]


def longest(values):
    return max(len(list(group)) for _,group in groupby(enumerate(sorted(values)),key=lambda x:x[1]-x[0]))


def summary(folder):
    report=read(folder/'matches.json')
    assert report['times']==digest(folder/'times.json')
    assert report['program']==digest(Path(src.__file__))
    assert report['browser']==digest(Path(src.__file__).with_suffix('.js'))
    assert report['table']==digest(src.TABLE) and report['prior']==digest(src.LEDGER)
    summaries=[]
    for case,(job,classes,path) in zip(report['cases'],src.prepare(),strict=True):
        assert all(case[k]==v for k,v in job.items())
        assert case['captures']==case['exact']==len(case['shots']) and not case['absent_groups']
        counts=Counter()
        for name,start,end,h,indices in case['shots']:
            assert classes[h]==indices and start<=end
            counts[h]+=1
        assert set(counts)==set(classes)
        # Consecutive identical rasters have no independently visible frame boundary.
        by_frame={j:h for h,ns in classes.items() for j in ns}
        order=[h for h,_ in groupby(by_frame[j] for j in range(job['frames']))]
        captured=[h for h,_ in groupby(s[3] for s in case['shots'])]
        assert len(order)==len(classes)
        starts=[i for i,h in enumerate(captured) if h==order[0]]
        assert starts[0]==0 and len(starts)>=2
        passes=[]
        for a,b in zip(starts,starts[1:]):
            section=captured[a:b]
            seen=set(section)
            assert section==[h for h in order if h in seen]
            passes.append(dict(observed=len(section),not_sampled=[classes[h] for h in order if h not in seen]))
        assert any(not r['not_sampled'] for r in passes)
        ending=captured[starts[-1]:]
        assert ending==[h for h in order if h in set(ending)]
        firsts=[]
        for j in ([0,1,2,3] if job['id']=='ring' else [0,37,68,112]):
            name,start,end,h,indices=next(s for s in case['shots'] if j in s[-1])
            with Image.open(folder/name) as shot:
                assert src.rgb(shot)==h==by_frame[j]
            firsts.append(dict(reference=j,match=indices,capture=name,timing_ms=[start,end],rgb=h))
        summaries.append(dict(**job,captures=len(case['shots']),elapsed_ms=case['elapsed_ms'],
                              matches=sum(counts.values()),observed=len(counts),
                              source_runs=len(order),passes=passes,unfinished_runs=len(ending),observed_runs=len(captured),
                              examples=firsts))
    assert job['id']=='pool'
    free=[]
    with Image.open(path) as im:
        for row in firsts:
            im.seek(row['reference'])
            cells=one_map(im.convert('RGB'))
            with Image.open(folder/row['capture']) as shot:
                assert cells==one_map(shot.convert('RGB'))
            free.append(cells)
    a,b,c,d=free
    assert b<a and c>b and d<c
    assert sorted(a-b)==[13,35,60,82,104]
    assert len(c-b)==14 and sorted(c-d)==[1,17,29,44,45,61,77,114]
    assert c-d<=c-b and (c-d).isdisjoint(a-b)
    sizes=[len(f) for f in free]
    runs=[longest(f) for f in free]
    assert sizes==[32,27,41,33] and runs==[1,1,4,2]
    return dict(program=digest(Path(__file__)),execution={k:v for k,v in report.items() if k!='cases'},
                raw_matches=digest(folder/'matches.json'),observations=summaries,
                pages=dict(rows=6,columns=20,variants=18,free=sizes,longest=runs,
                           request6=sorted(a-b),released5=sorted(c-b),request7=sorted(c-d),
                           released_not_taken=sorted((c-b)-(c-d))))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Private folder with browser captures required')
    result=summary(Path(sys.argv[1]).resolve(strict=True))
    for row in result['observations']:
        print(row['id'],row['observed'],row['source_runs'],row['observed_runs'])
    print(result['pages'])
    write(Path(__file__).with_suffix('.json'),result)
