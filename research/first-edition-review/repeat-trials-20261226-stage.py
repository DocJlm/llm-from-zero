"""Stage the two new reader pages and their links in a temporary local Pages rehearsal."""
from importlib import import_module
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import time

from part17_reader_zip import HERE,ROOT,read,digest,write

SELF=Path(__file__).resolve()
OLD='6a88835a7f610e99e02f7aa4aa6101b50c909842'
REV='2d6b17ef10f5783c6c400e3fa0d1dcb19a627c03'
prior=import_module('animal-prefixes-20261226')
base=prior.prior
physical=import_module('physical-stage-20261214')


def build(out):
    assert out.parent.parent==ROOT/'.references' and out.parent.name.startswith('trials-preview-')
    assert not out.exists() and shutil.disk_usage(out.parent).free>2_050_000_000
    physical.REV=REV
    tracked=physical.check_source()
    diff=physical.git('diff','--name-only',OLD,REV,'--',*physical.INPUTS)
    assert len(diff.splitlines())==16 and 'docs/zh-cn/labs/repeat-trials.md' in diff.splitlines(),diff
    out.mkdir()
    start=time.monotonic()
    env=dict(GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3')
    cmd=['node','--max-old-space-size=4864','--max-semi-space-size=8',
         'scripts/stage-pages.mjs',physical.PREVIEW]
    log=out/'build.log'
    trace=out/'samples.jsonl'
    with log.open('xb') as stdout,trace.open('x') as readings:
        subprocess.run(['node','scripts/build-catalog.mjs'],cwd=ROOT,stdout=stdout,stderr=subprocess.STDOUT,check=True)
        with subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,**env,'LLM_BOOK_REVIEW_DIR':str(out)},
                              stdout=stdout,stderr=subprocess.STDOUT) as child:
            physical.monitor.watch(child,readings,start)
            code=child.wait()
    print(log.read_text('utf8',errors='replace')[-360:],flush=True)
    assert code==0 and tracked==physical.check_source()
    stats=[json.loads(row) for row in trace.read_text('utf8').splitlines()]
    folder,=out.glob('pages-*')
    data=read(folder/'manifest.json')
    assert not data['uploaded'] and data['tag']==physical.PREVIEW
    stamp=dict(source=REV,manifest=digest(folder/'manifest.json'),samples=digest(trace),log=digest(log),
               code=code,settings=env,command=cmd,node=physical.node_version(),uploaded=False,
               git_objects=tracked,changed=diff,seconds=round(time.monotonic()-start,1),
               min_free=min(s[7] for s in stats),peak_private=max(s[1]+s[3] for s in stats))
    write(out/'build.json',stamp)
    print(stamp['seconds'],data['files'],flush=True)


def temporary_build(record):
    import tempfile
    scratch=ROOT/'.references'
    assert scratch.resolve()==scratch
    assert record==(Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews/repeat-trials-20261226').resolve()
    with tempfile.TemporaryDirectory(dir=scratch,prefix='trials-preview-') as tmp:
        holder=Path(tmp).resolve()
        assert holder.parent==scratch
        out=holder/'review'
        (record/'working-directory.txt').write_text(out.as_posix(),'utf8')
        try:
            build(out)
        finally:
            for name in ['build.log','samples.jsonl']:
                if (out/name).is_file():
                    shutil.copyfile(out/name,record/name)
        for name in ['build.json']:
            shutil.copyfile(out/name,record/name)
        shutil.copyfile(next(out.glob('pages-*/manifest.json')),record/'manifest.json')
        deadline=time.monotonic()+25*60
        while time.monotonic()<deadline:
            if (record/'complete.json').is_file():
                proof=read(record/'complete.json')
                if proof['manifest']==digest(record/'manifest.json') and proof['source']==REV:
                    print('verified',REV,flush=True)
                    return
            time.sleep(3)
        raise SystemExit('No completed QA record before temporary checkout closed')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Supply the path for a new local review record')
    temporary_build(Path(sys.argv[1]).resolve())
