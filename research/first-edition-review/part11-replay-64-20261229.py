"""Check the archive in its original interpreter, then produce and check a new report."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import json
import subprocess
import sys
from part11_proof import HERE,PREFIX,digest,git,pack,read,sha

SELF=Path(__file__).resolve()
PIN='3e2ed4345b041238ae509bc7b0a4d5897980eba0'
LAB='labs/64-test-time-selection/'
REF=LAB+'outputs/formal-v1/'
NEW=LAB+'outputs/my-run/'


@contextmanager
def unpack():
    archive,raw=pack(PIN)
    with TemporaryDirectory(prefix='rl64-') as name,ZipFile(BytesIO(raw)) as z:
        top=Path(name).resolve()
        assert len(set(z.namelist()))==len(z.namelist())==167 and not z.testzip()
        sources={}
        changed=set()
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith(PREFIX+LAB):continue
            k=item.filename.removeprefix(PREFIX)
            target=(top/k).resolve()
            assert target.is_relative_to(top/LAB) and not target.exists()
            data=z.read(item)
            if data!=git(PIN,k):changed.add(k)
            sources[k]=sha(data)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        assert len(sources)==22 and changed=={REF+'execution.json'}
        yield top,archive,sources
    assert not top.exists()


def call(top,python,file,*args,reject=None):
    # Insert just the trusted Lab64 directory, including for isolated CPython distributions.
    code="import runpy,sys;sys.argv=sys.argv[1:];sys.path.insert(0,'"+LAB+"');runpy.run_path(sys.argv[0],run_name='__main__')"
    r=subprocess.run([python,'-B','-X','utf8','-c',code,LAB+file,*args],cwd=top,capture_output=True,
                     timeout=180,encoding='utf8')
    if reject:
        assert r.returncode and reject in r.stderr,r.stderr[-420:]
        return
    if r.returncode:raise RuntimeError(r.stderr[-640:])
    return json.loads(r.stdout)


def verify(top,python,path,record):
    keys='python status mechanism_groups comparisons events model_runs random_samples report_replays_started check_suites_started'.split()
    data=call(top,python,'verify_saved.py','--run-dir',path,'--record',record)
    assert data==read(top/record) and data['status']=='pass'
    assert data['mechanism_groups']==23 and data['model_runs']==data['random_samples']==0
    assert data['report_replays_started']==data['check_suites_started']==1
    return {k:data[k] for k in keys}


def replay(python):
    with unpack() as (top,archive,sources):
        old=verify(top,python,REF,'old.json')
        assert old['python']=='3.12.10'
        print('original report',old,flush=True)
        result=call(top,sys.executable,'run.py','--out',NEW)
        assert result['status']=='complete' and result['report_builds_started']==result['check_suites_started']==1
        new=verify(top,sys.executable,NEW,'new.json')
        print('fresh report',new,flush=True)
        assert all(old[k]==new[k] for k in old if k!='python')
        match={}
        for k in ['fixture.json','checks.json','events.jsonl','report.json','pending-report.json']:
            assert (top/REF/k).read_bytes()==(top/NEW/k).read_bytes(),k
            match[k]=digest(top/NEW/k)
        frozen={p.relative_to(top):digest(p) for p in top.rglob('*') if p.is_file()}
        call(top,sys.executable,'run.py','--out',NEW,reject='FileExistsError')
        call(top,sys.executable,'verify_saved.py','--run-dir',NEW,'--record','new.json',reject='FileExistsError')
        assert frozen=={p.relative_to(top):digest(p) for p in top.rglob('*') if p.is_file()}
        assert all(digest(top/k)==v for k,v in sources.items())
    return dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,sources=sources,
                archived=old,new=new,identical=match,rejectedOverwrite=['run','verification'],released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--archived-python',type=Path,required=True)
    result=replay(parser.parse_args().archived_python.resolve(strict=True))
    target=SELF.with_suffix('.json')
    if target.exists():assert read(target)==result
    else:
        with target.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print('matched',list(result['identical']),'released')
