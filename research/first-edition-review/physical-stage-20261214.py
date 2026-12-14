"""Build an offline Pages rehearsal on a volume with room for the full files."""
from datetime import datetime,timezone
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from part17_reader_zip import HERE,ROOT,digest,read,write

monitor = import_module("joined-build-windows")
REV = 'b3e1a4300d6d05fed63f510faa4ad6a092610cf5'
PREVIEW = 'first-edition-rehearsal'
INPUTS = ['docs','labs','tests','scripts','package.json','package-lock.json','preview.config.mjs',
          '.github/workflows/pages.yml','publishing/site_release.py']


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf8').strip()


def check_source():
    assert git('rev-parse',REV+'^{commit}')==REV
    assert not git('diff','--name-only',REV,'--',*INPUTS)
    assert not git('ls-files','--others','--exclude-standard','--',*INPUTS)
    return dict(zip(INPUTS,git('rev-parse',*[REV+':'+f for f in INPUTS]).splitlines(),strict=True))


def build(out):
    assert __debug__ and sys.platform=='win32'
    assert out.parent==(Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews').resolve()
    assert shutil.disk_usage(out.parent).free>5_500_000_000
    before=check_source()
    out.mkdir()
    env=dict(GOMEMLIMIT='480MiB',GOMAXPROCS='3',RAYON_NUM_THREADS='3')
    cmd=['node','--max-old-space-size=4864','--max-semi-space-size=8',
         'scripts/stage-pages.mjs',PREVIEW]
    log=out/'build.log'
    trace=out/'samples.jsonl'
    started=datetime.now(timezone.utc).isoformat()
    begin=time.monotonic()
    with log.open('xb') as dest, trace.open('x') as samples:
        subprocess.run(['node','scripts/build-catalog.mjs'],stdout=dest,stderr=subprocess.STDOUT,
                       cwd=ROOT,check=True)
        assert check_source()==before
        with subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,**env,'LLM_BOOK_REVIEW_DIR':str(out)},
                              stdout=dest,stderr=subprocess.STDOUT) as proc:
            monitor.watch(proc,samples,begin)
            result=proc.wait()
    print(log.read_text('utf8',errors='replace')[-760:],flush=True)
    assert result==0 and before==check_source()
    data=[json.loads(s) for s in trace.read_text('utf8').splitlines()]
    folder,=[p for p in out.glob('pages-*') if p.is_dir()]
    info=read(folder/'manifest.json')
    assert info['uploaded'] is False and info['tag']==PREVIEW
    record=dict(start=started,command=cmd,settings=env,code=result,source=REV,git_objects=before,
                node=node_version(),catalog_rebuilt=True,seconds=round(time.monotonic()-begin,1),
                manifest=digest(folder/'manifest.json'),log=digest(log),samples=digest(trace),
                min_drive_free=min(row[7] for row in data),min_ram_free=min(row[5] for row in data),
                process_tree_peak=max(row[1]+row[3] for row in data),sample_count=len(data),
                driver=digest(Path(__file__)),monitor=digest(Path(monitor.__file__)),uploaded=False)
    write(out/'build.json',record)
    print(record['seconds'],info['files'],info['bytes'])


def node_version():
    return subprocess.check_output(['node','--version'],text=True).strip()


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve())
