"""Verify packaged records and optionally generate one fresh CPU result in a temporary root."""
from pathlib import Path
import argparse
import json
import os
import platform
import subprocess
import sys
from part12_parallel import PIN,SELF as BUNDLE,LABS,lab,report,unpack,key,read,digest

SELF=Path(__file__).resolve()
FIELDS={
    71:['actual','phases','messages','ring_snapshots','metadata_rejections','checks'],
    73:['costs','fixture','initial_shards','comparisons','operations','checkpoint','zero_work','payload'],
    74:['fixture','comparisons','costs','scope'],
    75:['cases','costs','render_calls','package_checks'],
    76:['config','comparisons','calls','logical_payload'],
}


def run(top,*args):
    proc=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,
        capture_output=True,encoding='utf8',errors='replace',timeout=270)
    if proc.returncode:
        raise RuntimeError((proc.stdout+'\n'+proc.stderr)[-1600:])


def verify(top,n,folder):
    rel=folder.relative_to(top).as_posix()
    run(top,lab(n)+'run_lab.py',*(['--verify',rel] if n<=72 else ['verify','--result',rel]))


def ddp(folder):
    r=read(folder/'run.json')
    assert r['status']=='complete' and not r['timed_out'] and r['temporary_cleanup']['status']=='complete'
    assert sorted((w['rank'],w['exitcode'],w['alive']) for w in r['workers'])==[(0,0,False),(1,0,False)]
    checks=r['validation']['comparisons']
    assert len(checks)==8 and all(item['coordinates']==54 for item in checks)
    counts=r['validation']['actual_completed']
    assert counts==dict(forward=10,backward=10,optimizer_step=6,model_construction=6,
                        ddp_construction=4,denominator_allreduce=4,group_init=2,ce_positions=48,valid_targets=22)
    results={}
    for case in ('A_unequal_targets','B_empty_rank'):
        for role in ('reference','rank-0','rank-1'):
            row=read(folder/(role+'-'+case+'.json'))
            results[role+'/'+case]={k:key(row[k]) for k in ('gradients','updated_parameters')}
    return dict(counts=counts,checks=len(checks),compared=432,maxAbsolute=max(c['max_absolute_error'] for c in checks),
                arrays=results)


def summary(n,path,old,new):
    if n==72:
        actual=ddp(path)
        assert actual==ddp(path.parent/'reference-linux-v1')
        return actual
    if n==71:
        assert new['status']=='complete' and len(new['messages'])==72 and len(new['ring_snapshots'])==7
    else:assert new['complete']
    checks=new['package_checks' if n==75 else 'checks']
    assert len(checks)=={71:16,73:8,74:7,75:9,76:7}[n]
    assert all(c['passed'] if 'passed' in c else c['status']=='passed' for c in checks)
    coords=new.get('comparisons',[])
    assert len(coords)=={73:52,74:207,76:33}.get(n,0) and all(x['passed'] for x in coords)
    fields={}
    for field in FIELDS[n]:
        assert old[field]==new[field],(n,field)
        fields[field]=key(new[field])
    counts=new['actual' if n==71 else 'calls' if n==76 else 'costs']
    return dict(counts=counts,checks=len(checks),compared=len(coords),matched=fields)


def replay(n,args):
    out=SELF.with_name(SELF.stem+f'-{n}.json')
    if args.run:
        assert not out.exists(),out.name
        assert sys.version_info[:2]==(3,12)
        if n==72:assert sys.platform=='linux'
    with unpack(n,args.archive) as (top,archive,sources):
        folder=top/lab(n)
        original=folder/report(n)
        old=read(original)
        verify(top,n,original.parent)
        print(n,'verified saved report',flush=True)
        if not args.run:return
        outdir=original.parent.parent/'new-reader-replay'
        assert not outdir.exists()
        cmd=['--output',outdir.relative_to(top).as_posix()]
        print(n,'starting one run',flush=True)
        run(top,lab(n)+'run_lab.py',*(cmd if n<=72 else ['run',*cmd]))
        print(n,'generation completed',flush=True)
        verify(top,n,outdir)
        new=read(outdir/original.name)
        facts=summary(n,outdir,old,new)
        assert all(digest(top/name)==d for name,d in sources.items())
        if n==72:assert not Path(new['temporary_cleanup']['directory']).exists()
        data=dict(lab=n,driver=digest(SELF),bundle=digest(BUNDLE),pin=PIN,archive=archive,sources=sources,
                  python=platform.python_version(),platform=sys.platform,reference=key(old),result=facts)
        if n in (72,74,76):
            from importlib.metadata import version
            data['torch']=version('torch')
            assert data['torch']=='2.8.0+cpu'
        if n==72:data['glooInterface']=os.getenv('GLOO_SOCKET_IFNAME')
    assert not top.exists()
    data['released']=True
    with out.open('x',encoding='utf8',newline='\n') as handle:
        json.dump(data,handle,indent=2,allow_nan=False,ensure_ascii=False)
        handle.write('\n')
    print(n,'verified new report',facts['checks'],facts['compared'],'released',flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('labs',nargs='+',type=int,choices=sorted(LABS))
    parser.add_argument('--archive',type=Path,help='Use an existing byte-identical ZIP instead of Git')
    parser.add_argument('--run',action='store_true',help='Generate once and write a new receipt per lab')
    args=parser.parse_args()
    assert len(set(args.labs))==len(args.labs)
    for n in args.labs:replay(n,args)
