"""Build a single local reader preview with automatic cleanup. Never upload or tag."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import shutil
import subprocess
import sys
import time

from part17_reader_zip import ROOT, HERE, digest, read, write

SELF=Path(__file__).resolve()
INPUTS=['docs','scripts','tests','publishing','.github','package.json','package-lock.json','preview.config.mjs']


def git(*args):
    return subprocess.check_output(['git','--no-optional-locks',*args],cwd=ROOT).decode('utf8').strip()


def confirm(pin):
    assert git('rev-parse','HEAD')==pin
    assert not git('status','--short','--',*INPUTS)


def build(work,pin):
    confirm(pin)
    assert shutil.disk_usage(work).free>2500000000
    env=dict(os.environ,GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3',LLM_BOOK_REVIEW_DIR=str(work))
    records={}
    def run(step,args):
        log=work/(step+'.log')
        start=time.monotonic()
        with log.open('xb') as stream:
            proc=subprocess.run(args,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        text=log.read_text('utf8','replace')
        if proc.returncode:
            raise RuntimeError(step,proc.returncode,text[-1300:])
        records[step]=dict(log=digest(log),seconds=round(time.monotonic()-start,1),exit=proc.returncode)
        print(step,records[step]['seconds'],flush=True)
        return text
    run('catalog',['node','scripts/build-catalog.mjs'])
    confirm(pin)
    node=run('tests',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
    total=int(re.search(r'^# tests (\d+)$',node,re.M)[1])
    assert total and all('# '+k in node.splitlines() for k in ['pass '+str(total),'fail 0','cancelled 0','skipped 0','todo 0'])
    tests=run('publish',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
    count=int(re.search(r'^Ran (\d+) tests? in ',tests,re.M)[1])
    assert count and tests.strip().endswith('OK')
    heap=int(os.environ.get('BOOK_PREVIEW_HEAP_MIB','4864'))
    if not 1024 <= heap <= 11264:
        raise ValueError('Invalid preview heap size')
    run('bundle',['node',f'--max-old-space-size={heap}','--max-semi-space-size=8',
                  'scripts/stage-pages.mjs','first-edition-rehearsal'])
    site,=work.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']=='first-edition-rehearsal' and not manifest['uploaded']
    confirm(pin)
    record=dict(source=pin,driver=digest(SELF),manifest=digest(site/'manifest.json'),logs=records,heapMiB=heap,
                tests=total,publishing=count,bytes=manifest['bytes'],assets=len(manifest['release']),uploaded=False)
    write(work/'started.json',record)
    (work/'started.json').replace(work/'build.json')
    return record


def main(parent,pin,report):
    assert re.fullmatch('[0-9a-f]{40}',pin)
    assert report.parent==HERE and report.suffix=='.json' and not report.exists()
    with TemporaryDirectory(dir=parent,prefix='book-'+pin[:9]+'-') as name:
        work=Path(name)
        print(work.name,flush=True)
        record=build(work,pin)
        due=time.monotonic()+1800
        while not (work/'verified.json').exists():
            if time.monotonic()>=due:
                raise TimeoutError("No verification report")
            time.sleep(3)
        result=read(work/'verified.json')
        assert result['build']==record and not result['uploaded']
        confirm(pin)
    assert not work.exists() and not report.exists()
    write(report,result)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    main(Path(sys.argv[1]).resolve(strict=True),sys.argv[2],Path(sys.argv[3]).resolve())
