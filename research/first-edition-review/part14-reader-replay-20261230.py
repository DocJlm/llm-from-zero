"""Replay Part XIV's distributed reader bundle from the private Git snapshot."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import platform
import re
import json
from part11_proof import HERE,ROOT,git,read,sha,digest

SELF=Path(__file__).resolve()
PIN='f588dc522ec2e2ce4fc6d85aa657edc641b59bfb'
BOOK='evaluation-reliability'
DATA='data-pretraining'
MANIFEST=HERE/'part14-bundle.json'
READER=import_module('part14-reader-check')


def bundle(name=BOOK):
    path=f'docs/public/labs/{name}/{name}.zip'
    raw=git(PIN,path)
    meta=dict(path=path,bytes=len(raw),sha256=sha(raw))
    assert meta['sha256']+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    sizes=json.loads(git(PIN,'docs/.vitepress/zip-sizes.json'))[meta['sha256']]
    with ZipFile(BytesIO(raw)) as z:
        paths=z.namelist()
        assert len(set(paths))==len(paths)=={BOOK:40,DATA:88}[name] and z.testzip() is None
        files={}
        for k in paths:
            rel=k.removeprefix(name+'/')
            assert k!=rel and re.fullmatch(r'[A-Za-z0-9_./-]+',rel)
            assert not set(rel.split('/'))&{'','.','..'}
            files[rel]=z.read(k)
        assert sizes==dict(files=len(files),unpacked=sum(map(len,files.values())),download=len(raw))
    if name==BOOK:
        assert digest(MANIFEST)==sha(git(PIN,MANIFEST.relative_to(ROOT).as_posix()))
        assert read(MANIFEST)==dict(archive=path,bytes=len(raw),sha256=sha(raw),members={k:sha(v) for k,v in files.items()})
    return meta,files


def main():
    meta,files=bundle()
    raw=git(PIN,meta['path'])
    assert sha(raw)==meta['sha256']
    dep=HERE/'part14-reader-check.py'
    assert digest(dep)==sha(git(PIN,dep.relative_to(ROOT).as_posix()))
    with TemporaryDirectory(prefix='evaluation-reader-') as tmp:
        root=Path(tmp)
        result=READER.run_reader(BytesIO(raw),root)
        tests=result.pop('scoring_tests')
        assert re.search(r'Ran 8 tests in [0-9.]+s\s+OK$',tests),tests
        after={p.relative_to(root/BOOK).as_posix():p.read_bytes() for p in (root/BOOK).rglob('*') if p.is_file()}
        changed=[k for k in files if files[k]!=after[k]]
        assert changed==['research/first-edition-review/part14-cpu-sheet/E07.json']
        assert set(after)-files.keys()=={'my-runs/report.json'}
        assert result['sheet']['total']==dict(planned=12,complete=11,passed=3,effective=3)
        assert result['rejected_changed_answer'] and result['refused_overwrite']
    assert not root.exists()
    receipt=dict(pin=PIN,archive=meta,manifest=digest(MANIFEST),reader=digest(dep),driver=digest(SELF),
                 python=platform.python_version(),tests=8,results=result,released=True)
    dst=SELF.with_suffix('.json')
    if dst.exists():assert read(dst)==receipt
    else:
        with dst.open('x',encoding='utf8',newline='\n') as f:
            json.dump(receipt,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    print(meta,receipt['tests'],result['sheet']['total'],'released')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
