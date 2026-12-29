"""One fresh execution per exercise. Compare values, never substitute timings for the historical run."""
from pathlib import Path
from statistics import median
import json
import subprocess
import sys
from part11_proof import read,digest,run
import part12_bundle as bundle
from part12_bundle import lab,unpack,key,RECEIPT

SELF=Path(__file__).resolve()


def same(a,b):
    import torch
    if type(a)!=type(b):return False
    if isinstance(a,torch.Tensor):return a.dtype==b.dtype and torch.equal(a,b)
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(v,b[k]) for k,v in a.items())
    if isinstance(a,(list,tuple)):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def load(path):
    import torch
    return torch.load(path,map_location='cpu',weights_only=True)


def profiling(old,new,r,d):
    recovery=read(old.parent/'trace-recovery-v1/report.json')
    assert r['status']=='failed' and len(r['checks'])==2
    assert recovery['status']=='complete' and len(recovery['checks'])==6
    assert recovery['historical_report_sha256']==digest(old/'report.json')
    assert d['complete'] and r['actual_counts']==d['actual_counts']
    assert d['actual_counts']['update']['completed']==30 and d['actual_counts']['forward_completed_target_presentations']==360
    assert len(d['checks'])==8 and all(v['passed'] for v in d['checks'])
    result={}
    for name in ['T4','T8']:
        item=d['shapes'][name]
        assert not any(item['state_checks'].values())
        samples=item['samples_ns']
        assert len(samples)==10 and min(samples)>0 and median(samples)==item['summary']['median_ns']
        assert sum(samples)==item['summary']['total_ns']
        diag=item['diagnostic']
        trace=read(new/diag['trace_file'])
        assert trace['traceEvents'] and diag['events'] and diag['aggregates']
        assert not any(e.get('cat') in ('kernel','gpu_memcpy','gpu_memset') for e in trace['traceEvents'])
        for file in ['S3.pt','timed-S5.pt','profiled-S5.pt']:
            x,y=load(old/name/file),load(new/name/file)
            for field in ['step','model','optimizer','buffers','cpu_rng']:
                assert same(x[field],y[field]),(name,file,field)
        recovery_file=load(old.parent/'trace-recovery-v1'/name/'recovered-S5.pt')
        assert set(recovery_file)=={'state','recovery_sources'}
        recovered=recovery_file['state']
        assert same(recovered,load(old/name/'timed-S5.pt'))
        for field in ['step','model','optimizer','buffers','cpu_rng']:
            assert same(recovered[field],y[field])
        result[name]=dict(samplesNs=samples,traceEvents=len(trace['traceEvents']),aggregates=len(diag['aggregates']),
                          recordedEvents=len(diag['events']),matchingStates=['S3','timed-S5','profiled-S5','old-recovered-S5'])
    return dict(checks=8,timings=result,counts=d['actual_counts'],historicalChecks=[2,6])


def checkpoint(old,new,r,d):
    assert d['complete'] and d['actual_counts']==r['actual_counts'] and d['observation_comparison']==r['observation_comparison']
    assert len(d['checks'])==8 and all(x['passed'] for x in d['checks'])
    for name in ('ordinary','checkpoint'):
        x,y=[load(path/(name+'.pt')) for path in [old,new]]
        for k in ('forward','after_backward','after_update'):
            assert same(x[k],y[k]),(name,k)
    return dict(checks=8,counts=d['actual_counts'],observations=d['observation_comparison'],sameNumericalEvidence=True)


def tiles(old,new,r,d):
    assert d['complete'] and d['groups']==r['groups'] and d['actual']==r['actual']
    counts=d['actual']
    assert counts['valid_outputs_written']==63 and counts['math_exp']['completed']==30
    summary={}
    for g in d['groups']:
        name=g['group']
        assert all(c['passed'] for c in g['checks']) and read(new/(name+'.json'))==g
        distinct=len({(x['array'],x['address']) for x in g['reads']})
        summary[name]=[len(g['checks']),len(g['reads']),distinct,len(g['stores'])]
    assert sum(v[0] for v in summary.values())==27
    return dict(checks=27,counts=counts,groups=key(d['groups']),summary=summary)


def attention(old,new,r,d):
    assert d['status']=='complete' and len(d['checks'])==10 and all(x['passed'] for x in d['checks'])
    fields=['actual','no_training','calls','cases','checks']
    assert all(d[k]==r[k] for k in fields)
    return dict(checks=10,counts=d['actual'],sameFields={k:key(d[k]) for k in fields})


def execute():
    assert sys.version_info[:2]==(3,12)
    results={}
    with unpack(67,68,69,70) as (top,archive,sources):
        for n,check in [(69,tiles),(70,attention),(67,profiling),(68,checkpoint)]:
            folder=lab(n)+'results/reader-check'
            old=top/lab(n)/'results/reference-v1'
            new=top/folder
            print('starting',n,flush=True)
            run(top,lab(n)+'run_lab.py','--output',folder)
            r,d=[read(x/'report.json') for x in (old,new)]
            print('completed',n,str(d.get('actual_counts',d.get('actual')))[:215],flush=True)
            entry=check(old,new,r,d)
            if n==70:
                for x in (old,new):run(top,lab(n)+'run_lab.py','--verify',str(x))
                entry['verifiedBoth']=True
            results[str(n)]=dict(reference=key(r),**entry)
            print('verified',n,entry['checks'],flush=True)
        assert all(digest(top/k)==h for k,h in sources.items())
    return dict(pin=bundle.PIN,archive=archive,sources=sources,runs=results,driver=digest(SELF),bundle=digest(bundle.SELF),
                python=sys.version.split()[0],torch=sys.modules['torch'].__version__,released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    target=RECEIPT.with_suffix('.json')
    if target.exists() and '--repeat' not in sys.argv:raise FileExistsError('Use --repeat for a new local check')
    record=execute()
    if target.exists():
        previous=read(target)
        for x in (record,previous):del x['runs']['67']['timings']
        assert record==previous
    else:
        with target.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(record,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    print('released',record['released'])
