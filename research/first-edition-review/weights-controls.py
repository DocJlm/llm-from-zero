"""Replay the six earlier teaching controls against both complete local builds."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE,digest,read,write

site=import_module('weights-full')
counts=dict(precision=16,boundaries=7,candidates=12,roles=12,adapters=9,optimizer=24)


def exercise(work,kind,origin,key,cli):
    parent=work/('exercise-'+key)
    parent.mkdir(exist_ok=True)
    stem=key+'-ui'
    files=[HERE/(stem+x) for x in ('.py','.js','-'+kind+'.json')]
    earlier=read(files[2])
    assert digest(files[0])==earlier['runner'] and digest(files[1])==earlier['script']
    query=read(HERE/(key+'-search-cases.json'))['targets'][-1]['query']
    config=dict(kind=kind,work=parent.as_posix(),query=query,base=origin+'/llm-from-zero/',
                cases=list(import_module(stem).cases()))
    assert len(config['cases'])==counts[key]
    runner=parent/(kind+'.js')
    runner.write_text(files[1].read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    actual=import_module('kimi-sparse').exercise(cli,runner)
    assert not actual['errors'],actual['errors'][:4]
    assert [r['width'] for r in actual['results']]==[320,1280]
    changed=[]
    for r,old in zip(actual['results'],earlier['report']['results'],strict=True):
        assert r['rank']==1 and r['dark']==(r['width']==320)
        assert abs(r['returnTo']-85)<6 and r['math']==old['math']
        assert r['checked']==[dict(px=p,states=counts[key]) for p in [17,22]]
        assert sorted(r['shots'])==sorted(old['shots']) and len(r['shots'])==2
        r['shots']={n:digest(parent/n) for n in r['shots']}
        changed.extend(n for n,h in r['shots'].items() if old['shots'][n]!=h)
    return dict(query=query,inputs={f.name:digest(f) for f in files},compared_with_partial=changed,report=actual)


def run(work,cli):
    assert __debug__
    result=dict(commit=site.HEAD,driver=digest(Path(__file__)),server=digest(HERE/'weights-full.py'),
                local_only=True,stamp={},observations={})
    for kind,port in [('normal',4341),('pages',4342)]:
        result['stamp'][kind]=digest(work/(kind+'-preview.json'))
        rows=result['observations'][kind]={}
        with site.local(work,kind,port) as origin:
            for key in counts:
                rows[key]=exercise(work,kind,origin,key,cli)
                print(kind,key,counts[key],rows[key]['compared_with_partial'],flush=True)
    write(HERE/'weights-controls.json',result)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),sys.argv[2])
