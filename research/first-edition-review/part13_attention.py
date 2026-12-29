"""Validate Lab43 directly from the two reader archives, without changing sparse rules."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import math
from part11_proof import ROOT,git,sha,digest

READER=import_module('part13-reader-replay-20261230')
ROOT43='labs/43-attention-positions/'
REPORT=ROOT43+'runs/2026-09-20-cpu-v1/report.json'
OTHER='docs/public/labs/architecture-experiments/architecture-experiments.zip'
SELF=Path(__file__).resolve()


def shape(x):
    if type(x) in (float,int):
        assert math.isfinite(x)
        return ()
    assert isinstance(x,list) and x
    unique={shape(y) for y in x}
    assert len(unique)==1
    return (len(x),)+next(iter(unique))


def attention():
    archive,files=READER.bundle(READER.BOOK)
    assert [k for k in files if k.startswith(ROOT43)]==[REPORT]
    raw=git(READER.PIN,OTHER)
    assert sha(raw)+'  '+OTHER[12:] in git(READER.PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(raw)) as z:
        prefix='architecture-experiments/'
        assert z.testzip() is None and z.read(prefix+REPORT)==files[REPORT]
        assert all(prefix+ROOT43+k in z.namelist() for k in ['config.json','README.md','verify_saved.py'])
    report=json.loads(files[REPORT])
    cfg=report['config']
    assert [cfg[k] for k in ('batch','length','width','query_heads','kv_heads','key_width','value_width','chunks')]==[
        2,7,6,4,2,4,3,[3,2,1,1]]
    assert cfg['device']=='cpu' and cfg['dtype']=='float64'
    assert report['cache']['positions']==list(range(7))
    assert shape(report['cache']['key'])==(2,2,7,4) and shape(report['cache']['value'])==(2,2,7,3)
    probs=report['probabilities']
    assert shape(probs)==(2,4,7,7)
    start=0
    blocks=[]
    for count in cfg['chunks']:
        end=start+count
        visible=[]
        for t in range(start,end):
            for heads in probs:
                for rows in heads:
                    assert min(rows[t][:t+1])>0 and abs(sum(rows[t])-1)<1e-12
                    assert rows[t][t+1:]==[0]*(6-t)
            visible.append(t+1)
        blocks.append([start,count,end,visible])
        start=end
    assert blocks==[[0,3,3,[1,2,3]],[3,2,5,[4,5]],[5,1,6,[6]],[6,1,7,[7]]]
    assert report['comparisons']['chunked_error']==2**-52
    return dict(archive=archive,pin=READER.PIN,sources={REPORT:sha(files[REPORT])},
                helper43=digest(SELF),other_sha256=sha(raw),blocks=blocks),report
