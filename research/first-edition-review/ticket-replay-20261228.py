"""Replay only the book's known Lean examples from the checked reader archive."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
PIN='943f0d9e7c4be049a8a24f8e43409000a8b84501'
BASE=ROOT/'.references/leanstral-20261108'
SLUGS=('papers/leanstral','labs/proof-contract')


def blob(path):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+path],cwd=ROOT)


def compare(temp,lean):
    source=BASE/'LeanstralSafeVerify/source/Main.lean'
    assert digest(source)=='9ede32477aacf1b533d14844517ddaa8ea65da45833b79fe70465ed9401b1761'
    rel='labs/proof-contract/proof-contract.zip'
    raw=blob('docs/public/'+rel)
    archive=sha256(raw).hexdigest()
    assert archive+'  '+rel in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=temp/'proof-contract'
    members={}
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for name in z.namelist():
            output=(temp/name).resolve()
            assert output.is_relative_to(folder)
            key=output.relative_to(folder).as_posix()
            buf=z.read(name)
            if output.suffix in ('.lean','.py') or key.startswith('reference/'):
                assert buf==(ROOT/'labs/166-proof-contract'/key).read_bytes()
            output.parent.mkdir(parents=True,exist_ok=True)
            with output.open('xb') as f:f.write(buf)
            members[key]=sha256(buf).hexdigest()
    assert len(list((folder/'examples').glob('*.lean')))==10
    env={k:v for k,v in os.environ.items() if k not in ('LEAN_PATH','PYTHONPATH','PYTHONHOME')}
    env['LEAN_NUM_THREADS']='2'
    def run(*cmd):
        return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*cmd],cwd=folder,env=env,timeout=900)
    old=json.loads(run('inspect_run.py','reference'))
    print('checked old',old,flush=True)
    completed=run('run.py','--lean',str(lean),'--verifier',str(source),'--timeout-seconds','180','--out','new')
    now=json.loads(run('inspect_run.py','new'))
    assert now['sources']==10 and now['compiled']==9 and now['scenarios']==10
    assert now['decisions']==dict(accepted=3,rejected=6,compile_error=1)
    a,b=[read(folder/key/'result.json') for key in ('reference','new')]
    assert all(a[k]==b[k] for k in ('compiled','results','verifier_sha256'))
    new_logs={p.name:digest(p) for p in (folder/'new/logs').glob('*.txt')}
    assert len(new_logs)==20
    differences=[k for k,h in sorted(new_logs.items()) if h!=members['reference/logs/'+k]]
    verdicts=b['results']
    assert [x['candidate'] for x in verdicts[-2:]]==['Counterexample','Counterexample']
    assert [v['verifier_exit'] for v in verdicts[-2:]][0]!=0 and verdicts[-1]['verifier_exit']==0
    return dict(archive=archive,members=len(members),zipBytes=len(raw),leanBinary=digest(lean),
                verifier=digest(source),old=old,now=now,stdout=sha256(completed).hexdigest(),
                compiled=b['compiled'],decisions=verdicts,newLogs=new_logs,logChanges=differences,
                oldResult=digest(folder/'reference/result.json'),newResult=digest(folder/'new/result.json'))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    lean=Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)>1 else BASE/'native/portable/bin/lean.exe'
    pages={'docs/zh-cn/'+p+'.md':sha256(blob('docs/zh-cn/'+p+'.md')).hexdigest() for p in SLUGS}
    with TemporaryDirectory(prefix='verify-ticket-') as work:
        report=compare(Path(work).resolve(),lean)
    assert not Path(work).exists()
    record=dict(program=digest(SELF),author=PIN,pages=pages,verdicts=report,released=True)
    print(report['now'],'different logs',report['logChanges'],flush=True)
    out=SELF.with_suffix('.json')
    if out.exists():assert record==read(out)
    else:write(out,record)
