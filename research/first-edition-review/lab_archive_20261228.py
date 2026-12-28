"""Read selected first-edition experiment packages without expanding the entire author tree."""
import hashlib
import json
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from part17_reader_zip import ROOT,digest,read,write

PIN='f674def797b188358f139dbf457398e29c9184ff'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def source(name):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+name],cwd=ROOT)


def extract(work,lab,path,prefix='',keep=None):
    path='labs/'+path
    raw=source('docs/public/'+path)
    h=sha(raw)
    assert h+'  '+path in source('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=work.resolve()
    count=0
    written={}
    with ZipFile(BytesIO(raw)) as z:
        assert len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None
        for member in z.infolist():
            name=member.filename
            if member.is_dir() or keep and not keep(name):continue
            assert name.startswith(prefix) and not set(name)&set(':\\')
            key=name.removeprefix(prefix)
            target=(work/key).resolve()
            assert target.is_relative_to(folder) and '..' not in Path(key).parts
            b=z.read(member)
            if key.endswith('.py'):
                src=key if key.startswith('labs/') else 'labs/'+lab+'/'+key
                assert b==(ROOT/src).read_bytes(),src
                count+=1
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(b)
            written[key]=sha(b)
    assert count>0
    return dict(path=path,archive=h,bytes=len(raw),members=len(z.namelist()),expanded=len(written),python=count,
                manifest=sha(json.dumps(written,sort_keys=True).encode()))


def call(folder,*args,deadline=300,stdlib=False,expected=0,interpreter=None):
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    env.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
               PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
    proc=subprocess.run([interpreter or sys.executable,'-B','-X','utf8',*(['-S'] if stdlib else []),*args],
                        cwd=folder,env=env,timeout=deadline,capture_output=True,stdin=subprocess.DEVNULL)
    out=(proc.stdout+proc.stderr).decode('utf8','replace')
    if proc.returncode!=expected:raise RuntimeError(args[0],proc.returncode,out[-950:])
    return out


def save(program,pages,report):
    names=['docs/zh-cn/labs/'+slug+'.md' for slug in pages]
    data=dict(author=PIN,program=digest(program),helper=digest(Path(__file__)),
              pages={name:sha(source(name)) for name in names},results=report,released=True)
    path=program.with_suffix('.json')
    if path.exists():assert read(path)==data
    else:write(path,data)
