"""Match 1305 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='2b6f1f067737a5bf88df1521424638f63253d622'
STEM='research/first-edition-review/part13e-goals-20261230'
TESTS=["tests/batch-reservations.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['extra']==replay['cpu'] and set(lab['spans'])=={'R01-A-C1','R02-B-C2','R03-B-C2','R04-A-C1'}
    from zipfile import ZipFile
    from io import BytesIO
    with ZipFile(BytesIO(files[lab['extra']['path']])) as cpu:
        for name,spans in lab['spans'].items():
            assert len(spans)==6
            for i,pair in enumerate(spans,1):
                r=json.loads(cpu.read(f'inference-cpu-record/attempt/{name}/Q{i:02}/outer-result.json'))
                assert [r['subprocess_call_offset_seconds'],r['subprocess_return_offset_seconds']]==pair
            assert max(sum(a<=x<b for a,b in spans) for x,_ in spans)==int(name[-1])
    assert lab['example']['visible']==[[0,1,2],[3],[3,4],[3,4,5],[3,4,5,6]]
    assert lab['example']['joined'][1]=='1' and lab['example']['wrong'][1]=='181/4'
    assert len(site['links'])==4 and len(site['states'])==96
    seen=set()
    for key,frames in lab['cases'].items():
        assert len(frames)==(4 if key=='continuous-12' else 6)
        assert sum(r['offsets'][-1] for r in frames)==13 and frames[-1]['reserved']==0
        assert [r['output'] for r in frames[-1]['rows']]==[4,1,2]
    for w,px,n,key,*data in site['states']:
        assert n==1305
        if key in ('exercise','clamp'):
            assert data==([px==17] if key=='exercise' else ['4'])
            seen.add((w,px,key))
            continue
        i,out=data
        seen.add((w,px,key,i))
        mode,capacity=key.split('-')
        frame=lab['cases'][key][i]
        a,b,c,d=[frame[k] for k in ['before','added','freed','reserved']]
        assert d==a+b-c and 0<=d<=a+b<=int(capacity)
        assert out[0]==['按轮接纳' if mode=='continuous' else '锁住整批',capacity+' 槽',str(i+1)]
        assert out[1]==[[r['id']+' · '+r['status'],'本轮输入 '+str(r['input']),
                        '累计输出 '+str(r['output']),'已处理位置 '+str(r['cached'])] for r in frame['rows']]
        assert out[2]==('C 在等 · '+frame['wait'] if frame['wait'] else '')
        assert out[3]==[str(frame['offsets']),f'{a} + {b} = {a+b}',str(c),f'{int(capacity)-d} / {capacity} 槽']
    assert len(seen)==96


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1305],TESTS,check)
