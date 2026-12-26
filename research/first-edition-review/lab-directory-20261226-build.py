"""Create a temporary Pages preview for the including the embedded lab links. No upload or tag."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys
import time

from part17_reader_zip import ROOT, digest, read, write

SELF=Path(__file__).resolve()


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf8').strip()


def build(work):
    work.mkdir()
    source=git('rev-parse','HEAD')
    assert not (work/'build.json').exists()
    assert not git('status','--porcelain','--','docs','scripts','tests','package.json','package-lock.json','publishing')
    state={}
    env={**os.environ,'GOMAXPROCS':'3','GOMEMLIMIT':'480MiB','RAYON_NUM_THREADS':'3'}
    def run(name,command):
        target=work/(name+'.log')
        with target.open('xb') as log:
            subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT,check=True)
        state[name]=digest(target)
        print(name,state[name],flush=True)
        return target.read_text('utf8','replace')
    run('catalog',['node','scripts/build-catalog.mjs'])
    assert not git('diff','--name-only','HEAD','--','docs')
    tests=run('node',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
    assert all('# '+item in tests.splitlines() for item in ['tests 740','pass 740','fail 0','skipped 0','cancelled 0','todo 0'])
    check=run('publishing',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
    assert 'Ran 19 tests' in check and check.strip().endswith('OK')
    assert shutil.disk_usage(work).free>1800000000
    with TemporaryDirectory(prefix='payload-',dir=work) as path:
        stage=Path(path)
        env['LLM_BOOK_REVIEW_DIR']=path
        run('bundle',['node','--max-old-space-size=4864','--max-semi-space-size=8',
                      'scripts/stage-pages.mjs','first-edition-rehearsal'])
        folder,=stage.glob('pages-*')
        manifest=read(folder/'manifest.json')
        assert not manifest['uploaded'] and len(manifest['release'])==29
        assert source==git('rev-parse','HEAD')
        assert not git('diff','--name-only','HEAD','--','docs','scripts','tests','publishing')
        shutil.copyfile(folder/'manifest.json',work/'manifest.json')
        record=dict(source=source,uploaded=False,manifest=digest(folder/'manifest.json'),
            driver=digest(SELF),logs=state,code=0,tests=740,publishing=19)
        write(stage/'build.json',record)
        (work/'root.txt').write_text(str(folder),'utf8')
        write(work/'build.json',record)
        print('verify',record,flush=True)
        until=time.monotonic()+1800
        while not (work/'verified.json').is_file():
            if time.monotonic()>=until:
                raise TimeoutError('No verification report')
            time.sleep(2)
        report=read(work/'verified.json')
        assert report['build']==record and not report['uploaded']
    assert not stage.exists()
    write(work/'closed.json',dict(sha256=digest(work/'verified.json'),source=source))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    build(Path(sys.argv[1]).resolve())
