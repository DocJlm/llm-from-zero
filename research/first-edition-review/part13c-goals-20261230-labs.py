"""Read the archived tensors with the actual student program and check the illustrative mask against real cache updates."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
from part11_proof import ROOT,HERE,digest,read,save,sha,run
from part13_attention import READER,REPORT,attention

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/13-inference-deployment/kv-cache.md'
RUN=HERE/'part13-cache-layers-20261230.json'
SMOL='research/reading/smollm-switches-20261227'
SOURCES='research/reading/inference-kv-cache-source-manifest.json'


def inspect(book):
    layer=read(RUN)
    assert layer['driver']==digest(RUN.with_suffix('.py')) and layer['released']
    assert layer['sources']==book['sources'] and layer['helper']==book['helper43']
    assert layer['loader']==digest(HERE/'part13-generation-cpu-20261230.py')
    assert layer['cache_utils'] in (ROOT/SOURCES).read_text('utf8')
    assert layer['mismatch']==dict(error='RuntimeError',keyWritten=True,valuesZero=True,shape=[2,2,12,4])
    assert layer['zero_key_length']==2
    cases={}
    for plan,steps in layer['runs'].items():
        for window in (0,1):
            for step in steps:
                start,end=step['start'],step['end']
                assert step['dynamic']==end*224 and step['equal_width_static']==3072
                before=list(range(start))
                full=list(range(end))
                remaining=step['retained'] if window else full
                source=step['returned'] if window else full
                assert step['returned']==before[-3:]+list(range(start,end))
                assert step['retained']==full[-3:]
                held=step['backingBytes'] if window else step['dynamic']
                assert held==len(source)*224 and step['retainedBytes']==len(full[-3:])*224
                for q in range(start,end):
                    ids=full[:q+1]
                    if window:ids=ids[-4:]
                    assert set(ids)<=set(source)
                    slots=['未写' if i>=end else '未来' if i>q else '可见' if i in ids else '窗外' for i in range(12)]
                    cases[f"{'+'.join(plan)}:{window}:{q}"]=dict(start=start,end=end,slots=slots,visible=ids,
                              returned=source,kept=remaining,retained=len(remaining)*224,held=held)
    assert len(cases)==28
    return cases


def smol():
    old=read(ROOT/(SMOL+'-trial.json'))
    assert old['loader']==digest(ROOT/(SMOL+'-inputs.py'))
    ex=old['experiment']
    assert ex['check']==digest(ROOT/(SMOL+'-trial.py')) and ex['version']=='4.57.6'
    model=ex['model']
    assert model['actualFlags']==[1,1,1,0] and model['vocabulary']==64 and model['weights']=='random'
    for group in ('plain','loaded'):
        for run_data in model[group]:
            enabled=run_data['mode']=='on' or (run_data['mode']=='inherit' and group=='loaded')
            assert run_data['sequence']==[3,5,7,11,11,11,11]
            assert run_data['calls']==[[n,enabled] for n in ([4,1,1] if enabled else [4,5,6])]
            if enabled:assert run_data['cache']['bytes']==1536
            else:assert run_data['cache'] is None
    for length,phase in enumerate(model['phases'],4):
        assert phase['processed']==length and phase['maxAbs']<1e-6
        assert phase['cache']['layers']==[dict(shape=[1,1,length,8],bytes=length*64)]*4
        assert phase['cache']['bytes']==length*256
    return [v['maxAbs'] for v in model['phases']]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    book,report=attention()
    cases=inspect(book)
    src,=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    with TemporaryDirectory(prefix='inspect-kv-') as d:
        top=Path(d)
        p=top/REPORT
        p.parent.mkdir(parents=True)
        p.write_bytes(READER.bundle(READER.BOOK)[1][REPORT])
        (top/'inspect_kv.py').write_text(src,'utf8')
        output=run(top,'-S','inspect_kv.py')
        assert run(top,'-S','inspect_kv.py',str(p))==output and digest(p)==book['sources'][REPORT]
        lines=output.splitlines()
        assert [l.split(': ',1)[1] for l in lines[:7]]==['[0, 1, 2, 3, 4, 5, 6]','(2, 2, 7, 4)',
                   '(2, 2, 7, 3)','196','float64','1568','392']
        assert len(lines)==11
        for line in lines[7:]:
            field,x=line.split()
            assert report['comparisons'][field]==float(x)
    assert not top.exists()
    save(SELF,dict(**book,pages={PAGE:digest(ROOT/PAGE)},cases=cases,layer=digest(RUN),smol=smol(),
                   listing=sha(src.encode()),lines=lines))
