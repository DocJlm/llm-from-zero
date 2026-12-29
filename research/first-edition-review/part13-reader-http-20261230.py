"""Replay archived response bodies against the packaged client on loopback, no inference."""
from collections import Counter
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import platform
import sys
from part11_proof import ROOT,HERE,sha,git,digest,read

SELF=Path(__file__).resolve()
reader=import_module('part13-reader-replay-20261230')
saved=import_module('part13-service-replay')


def main():
    if not __debug__ or sys.version_info[:2]!=(3,12):raise ValueError('Python 3.12 with assertions required')
    previous=Path(saved.__file__).with_suffix('.json')
    for path in [previous,Path(saved.__file__)]:
        assert path.read_bytes()==git(reader.PIN,path.relative_to(ROOT).as_posix())
    original=read(previous)
    book,files=reader.bundle(reader.BOOK)
    cpu,_=reader.bundle(reader.CPU)
    assert original['reader']==book['sha256'] and original['cpu']==cpu['sha256']
    raw=git(reader.PIN,cpu['path'])
    assert sha(raw)==cpu['sha256']
    modules=['client','probe','test_client','test_loopback']
    with TemporaryDirectory(prefix='reader-local-') as d, ZipFile(BytesIO(raw)) as z:
        top=Path(d).resolve()
        for stem in modules:
            assert stem not in sys.modules
            name=stem+'.py'
            (top/name).write_bytes(files['labs/80-model-service/'+name])
        sys.path.insert(0,str(top))
        try:
            rows=[saved.replay(top/str(i),n,z) for i,n in enumerate(z.namelist()) if n.endswith('/response.body')]
            for stem in modules:
                name=stem+'.py'
                assert Path(sys.modules[stem].__file__).resolve()==top/name
                assert (top/name).read_bytes()==files['labs/80-model-service/'+name]
        finally:
            sys.path.pop(0)
            for stem in modules:sys.modules.pop(stem,None)
    assert not top.exists()
    assert len(rows)==27 and rows==original['records']
    runs=[test for r in rows for test in r['tests']]
    modes=Counter(t['envelope'] for t in runs)
    status=Counter(t['status'] for t in runs)
    assert len(runs)==53 and status['client_error']==26 and status['client_stopped']==1
    assert sum(t['code']==0 for t in runs)==26
    out=dict(pin=reader.PIN,driver=digest(SELF),replay=digest(Path(saved.__file__)),previous=digest(previous),
             bundle=digest(Path(reader.__file__)),cpu=cpu['sha256'],archive=book['sha256'],python=platform.python_version(),
             records=len(rows),matched=reader.key(rows),tests=len(runs),modes=modes,status=status,released=True)
    path=SELF.with_suffix('.json')
    if path.exists():assert read(path)==out
    elif '--record' in sys.argv:
        with path.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('released',len(rows),len(runs),dict(modes),dict(status))


if __name__=='__main__':
    main()
