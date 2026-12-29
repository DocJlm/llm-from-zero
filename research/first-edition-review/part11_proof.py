"""Shared checks for the reinforcement lessons. Read sparse ZIPs from Git without reopening them."""
from contextlib import contextmanager, redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ZIP='docs/public/labs/reinforcement-experiments/reinforcement-experiments.zip'
PREFIX='reinforcement-experiments/'
COURSE='docs/zh-cn/course/11-reinforcement/'


def sha(b):
    return sha256(b).hexdigest()


def digest(file):
    return sha(file.read_bytes())


def read(file):
    return json.loads(file.read_bytes())


def git(pin,path):
    return subprocess.check_output(['git','show',pin+':'+path],cwd=ROOT)


def pack(pin):
    raw=git(pin,ZIP)
    inventory=git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    assert sha(raw)+'  '+ZIP.removeprefix('docs/public/') in inventory
    return dict(path=ZIP,sha256=sha(raw),bytes=len(raw)),raw


@contextmanager
def lab_files(pin,lab,count):
    info,raw=pack(pin)
    with ZipFile(BytesIO(raw)) as z,TemporaryDirectory(prefix='rl-reader-') as folder:
        top=Path(folder).resolve()
        paths={}
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith(PREFIX+lab+'/'):
                continue
            key=item.filename.removeprefix(PREFIX)
            assert re.fullmatch(r'[-a-zA-Z0-9_./]+',key) and key not in paths
            target=(top/key).resolve()
            assert target.is_relative_to(top/lab) and not target.exists()
            data=z.read(item)
            assert data==git(pin,key),key
            paths[key]=sha(data)
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(data)
        assert len(paths)==count
        yield top,info,paths
    assert not top.exists()


def listings(lesson,count):
    content=(ROOT/lesson).read_text('utf8')
    code=re.findall(r'^```python\n(.*?)^```$',content,re.M|re.S)
    assert len(code)==count and content.count('```python')==count
    for src in code:
        out=StringIO()
        scope={'__name__':'__main__'}
        with redirect_stdout(out):
            exec(compile(src,lesson,'exec'),scope)
        yield scope,dict(sha256=sha(src.encode()),output=out.getvalue().splitlines())


def run(top,*args):
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,
                          capture_output=True,encoding='utf-8',timeout=240)
    if result.returncode:
        raise RuntimeError((result.stdout+result.stderr)[-1200:])
    return result.stdout.strip()


def save(source,data):
    assert __debug__
    out=source.with_suffix('.json')
    data=dict(data,driver=digest(source),helper=digest(Path(__file__)),released=True)
    raw=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    assert str(ROOT) not in raw and ROOT.as_posix() not in raw
    if out.exists():
        assert out.read_text('utf8')==raw
    else:
        with out.open('x',encoding='utf8',newline='\n') as f:
            f.write(raw)
    print(out.name,len(data['pages']),'lessons',len(data['cases']),'cases',len(raw.encode()),'bytes')
