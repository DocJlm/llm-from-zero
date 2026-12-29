"""Run Labs 61–63 from a single pinned ZIP. A separate process verifies each archived and new result."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

from part11_proof import ROOT,HERE,PREFIX,digest,git,pack,read,run,sha

SELF=Path(__file__).resolve()
PIN='4354d973c95352ed0f89692a87d39d0ade2be241'
LABS={61:'61-ppo-clipping',62:'62-group-relative-objectives',63:'63-answer-verifiers'}


def key(r):
    return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode())


def extract(top,raw):
    names={}
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==167
        assert not z.testzip()
        for f in z.infolist():
            assert f.filename.startswith(PREFIX)
            name=f.filename.removeprefix(PREFIX)
            if f.is_dir() or not name.startswith(tuple('labs/'+v+'/' for v in LABS.values())+
                    ('research/reading/ppo-course-','research/reading/grpo-course-','research/reading/verifier-course-')):
                continue
            dest=(top/name).resolve()
            assert dest.is_relative_to(top) and not dest.exists()
            b=z.read(f)
            assert git(PIN,name)==b,name
            names[name]=sha(b)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(b)
    assert [sum(k.startswith('labs/'+lab+'/') for k in names) for lab in LABS.values()]==[13,21,9]
    assert len(names)==53
    return names


def one(top,n):
    base='labs/'+LABS[n]+'/'
    old=base+'outputs/cpu-formal-v1'
    fresh=base+'outputs/my-run'
    def verify(path):
        result=json.loads(run(top,'-S',base+'verify_saved.py',path))
        assert result['status'] in ('pass','verified')
        return result
    archived=verify(old)
    args=[base+'run_lab.py','--output-dir',fresh]
    stdout=json.loads(run(top,*(([] if n==61 else ['-S'])+args)))
    assert stdout['status'] in ('passed','pass')
    verified=verify(fresh)
    a,b=[read(top/d/'report.json') for d in (old,fresh)]
    assert a['results']==b['results'],n
    old_files={p.relative_to(top/fresh).as_posix():digest(p) for p in (top/fresh).rglob('*') if p.is_file()}
    other=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,timeout=90)
    assert other.returncode!=0 and ('FileExistsError' in other.stderr.decode() or 'exist' in other.stderr.decode().lower())
    assert old_files=={p.relative_to(top/fresh).as_posix():digest(p) for p in (top/fresh).rglob('*') if p.is_file()}
    if n==61:
        assert a['verification']==b['verification'] and a['fixture']==b['fixture']
        assert a['sources'][:-1]==b['sources'][:-1] and a['sources'][-1]!=b['sources'][-1]
        assert archived['verifier_identity']['historical_archive'] and verified['verifier_identity']['historical_archive'] is None
        assert archived['mechanism_checks']==verified['mechanism_checks']==32
        assert b['results']['budget']==dict(autograd_calls=5,optimizer_steps=0,critic_fit_steps=0,rollout_samples=0)
        assert b['environment']['torch']=='2.8.0+cpu'
        extra=dict(torch=b['environment']['torch'],budget=b['results']['budget'],checks=32,
                   difference=b['verification']['max_finite_difference_error'])
    elif n==62:
        assert a['fixture']==b['fixture'] and a['verification']==b['verification']
        assert a['generation_sources']!=b['generation_sources'] and a['provenance']['run_plan']!=b['provenance']['run_plan']
        assert archived['checks']==verified['checks']==28
        assert a['execution']['counters']==b['execution']['counters']
        extra=dict(counters=b['execution']['counters'],checks=28,difference=b['verification']['max_finite_difference_error'])
    else:
        assert stdout['cases']==b['results']['status_checks_passed']==b['results']['calls_completed']
        assert a['context']['generation_sources']!=b['context']['generation_sources']
        extra=dict(cases=stdout['cases'],cross=b['results']['cross_case_checks'])
    print(n,extra,flush=True)
    return dict(archivedReport=digest(top/old/'report.json'),verifiedArchived=True,verifiedNew=True,refusedOverwrite=True,
                equalResults=True,results=key(b['results']),newFiles=len(old_files),**extra)


def main():
    archive,raw=pack(PIN)
    assert archive['sha256']==read(HERE/'reader-packages-20261229.json')['archives'][archive['path'].removeprefix('docs/public/')]['after']
    with TemporaryDirectory(prefix='rl-61-63-') as tmp:
        top=Path(tmp).resolve()
        sources=extract(top,raw)
        runs={str(n):one(top,n) for n in LABS}
        assert all(digest(top/p)==s for p,s in sources.items())
    assert not top.exists()
    data=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,
              sources=sources,runs=runs,python=sys.version.split()[0],released=True)
    out=SELF.with_suffix('.json')
    if out.exists():assert read(out)==data
    else:
        with out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    print('released',len(sources))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
