"""Run the real Node download tests with physical packages, then inspect the projected S5 files."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

runner=import_module('reader-object-view-20261230')
scan=import_module('reader-profile-scan-20261230')
SELF=Path(__file__).resolve()
PYTHON='scripts/index-tensor-files.py'
TEST='tests/tensor-files.test.mjs'


def stage(repo,tip,folder):
    files=runner.p.step.files(repo,tip)
    names=set(['package.json',TEST,'scripts/pages-downloads.json','docs/public/labs/archive-checksums.txt',
               'docs/public/notices/reader-versions.txt','docs/public/notices/experiment-packages.txt',
               'docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/data/lab-downloads.data.js',
               'docs/.vitepress/theme/utils/lab-downloads.mjs'])
    names.update('docs/.vitepress/'+k+'.json' for k in ('notice-versions','application-versions','voice-version','recorded-paths','tensor-files'))
    def grab(key):return runner.git(repo,'show',tip+':'+key)
    entries=json.loads(grab('docs/.vitepress/theme/data/catalog.json'))
    names.update('docs/zh-cn/'+row['slug']+'.md' for row in entries)
    sums={'docs/public/'+path:key for key,path in (s.split('  ',1) for s in grab('docs/public/labs/archive-checksums.txt').decode().splitlines())}
    assert len(entries)==560 and len(sums)==201
    names.update(sums)
    reverse={}
    for p in sorted(names):
        assert p in files and '..' not in Path(p).parts and not Path(p).is_absolute()
        reverse.setdefault(files[p][1],[]).append(p)
    total=0
    for oid,kind,data in scan.stream(repo,reverse.keys()):
        assert kind=='blob'
        for name in reverse[oid]:
            out=folder/name
            assert out.resolve().is_relative_to(folder)
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb') as f:f.write(data)
            if name in sums:assert digest(out)==sums[name]
            total+=len(data)
    # Run the candidate checker from the author checkout; it is a later tool than the book build.
    (folder/PYTHON).write_bytes((ROOT/PYTHON).read_bytes())
    return dict(selected=len(names),bytes=total,pages=len(entries),archives=len(sums))


def inspect(view,repo,tip):
    env=dict(os.environ,GIT_DIR=str(repo),GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',
             GIT_ALLOW_PROTOCOL='file',GIT_NO_REPLACE_OBJECTS='1')
    assert not runner.git(repo,'remote')
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='checked-zips-') as directory:
        root=Path(directory).resolve(strict=True)
        record=stage(repo,tip,root)
        print('prepared',record,flush=True)
        result=subprocess.run(['node','--test','--test-reporter=tap',TEST],env=env,cwd=root,capture_output=True,timeout=125)
        output=(result.stdout+result.stderr).decode('utf8','replace')
        if result.returncode:raise RuntimeError(output[:640])
        assert all(k in output.splitlines() for k in ['# tests 3','# pass 3','# fail 0','# skipped 0'])
        checks=subprocess.check_output([sys.executable,'-B','-X','utf8',PYTHON,'--compare-tree',tip],cwd=root,env=env,timeout=350)
        checked=json.loads(checks)
        assert checked['tree']==tip and checked['archives']==201 and checked['matched']==36
        assert not checked['rebound'] and checked['gitBlobs']==330
        assert checked['distinct']==3226 and checked['counts']['archive_only']=={'checkpoint-selection.zip':2890,'answer-windows.zip':6}
        print('actual tensor copies',checked['gitBlobs'],flush=True)
    assert not root.exists()
    verify=runner.p.a.v
    index=verify.table(runner.git(repo,'show',tip+':'+verify.TABLE))
    comparison=verify.verify(index,verify.load(repo,tip,index))
    assert comparison==runner.edition['build']['selection']['records'] and comparison['paths']==4205
    return dict(reader=tip,tool=digest(ROOT/PYTHON),test=digest(ROOT/TEST),program=digest(SELF),
                tests=3,selection=record,scan=checked,records=comparison,released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    view=runner.reopen(Path(sys.argv[1]))
    repo=view.parent/'screened.git'
    tip=read(view.parent/'projection.json')['reader']
    data=inspect(view,repo,tip)
    write(view.parent/'tensor.json',data)
    print('temporary test files released',data['records']['paths'])
