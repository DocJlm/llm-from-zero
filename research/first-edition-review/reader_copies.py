"""Rehearse published commands in throwaway copies. Only the listed local ZIP digests are used."""
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
from pathlib import Path,PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import platform
import subprocess
import sys

from relocation_inputs import HERE,ROOT,PUBLIC,checksum,DIGEST,match,save

PIN='e7613c56730ee35c0d5b6cab697da6bddd4d8765'
LABELS=ROOT/'docs/.vitepress/recorded-paths.json'
assert checksum(LABELS)=='d7a3be39b649ebf7ed77dfb214730d9972e06f287bfafb423300b78588c6c363'
old_labels=LABELS.read_bytes()
for change in json.loads((ROOT/'docs/.vitepress/notice-versions.json').read_bytes()):
    if change['path'].startswith(('labs/154-','labs/156-')):
        assert old_labels.count(change['current'].encode())==1
        old_labels=old_labels.replace(change['current'].encode(),change['previous'].encode())
assert sha256(old_labels).hexdigest()=='5e70bbaa82b97879721288ec5cacaa38151aca8d5b4c6e50874ff19dbdee6aea'
voice=json.loads((ROOT/'docs/.vitepress/voice-version.json').read_bytes())
assert old_labels.count(voice['current'].encode())==1
old_labels=old_labels.replace(voice['current'].encode(),voice['previous'].encode())
assert sha256(old_labels).hexdigest()=='ff17fa3c8b5244be87602cd7eab5fa1ca06b4c7aedc4f19d8e23aab0483ebfb3'
ROWS=json.loads(LABELS.read_bytes())
SCRIPTS=set(subprocess.check_output(['git','ls-tree','-r','--format=%(objectname)',PIN,'labs','research'],cwd=ROOT).splitlines())


def read(p):
    return json.loads(p.read_bytes())


def sha(data):
    return sha256(data).hexdigest()


def stable(data):
    return sha(json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode())


def git_id(b):
    from hashlib import sha1
    return sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest().encode()


def compare_script(i,k,b):
    if i==3 and k=='labs/132-bebop-rejection/run.py':
        current=(ROOT/k).read_bytes()
        guard=b'\nif not __debug__:\n    raise SystemExit("Checks require assertions. Run without -O, -OO or PYTHONOPTIMIZE.")\n\n'
        assert current.count(guard)==1 and b==current.replace(guard,b'')
        b=current
    assert git_id(b) in SCRIPTS,k


def extract(i,root):
    row=ROWS[i]
    source=PUBLIC/row['path']
    raw=source.read_bytes()
    assert sha(raw)==DIGEST[row['path']]==row['hash']
    contents={}
    programs=0
    with ZipFile(BytesIO(raw)) as z:
        assert match(z.read(row['member']))
        for f in z.infolist():
            name=f.filename
            p=PurePosixPath(name)
            assert p.as_posix()==name and not p.is_absolute() and '..' not in p.parts and ':' not in name
            assert '\\' not in name and not f.is_dir() and (f.external_attr>>28)!=10
            assert not any(part.rstrip(' .')!=part or not part for part in p.parts)
            assert name.casefold() not in contents
            b=z.read(f)
            if name.endswith('.py'):
                compare_script(i,name,b)
                programs+=1
            contents[name.casefold()]=(name,sha(b))
            out=root/p
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb') as sink:sink.write(b)
    original=dict(contents.values())
    assert len(original)==len(contents) and programs>0
    return original,dict(zip=row['path'],sha256=sha(raw),example=row['member'],members=len(original),
                         scripts=programs,tree=stable(original))


def invoke(root,cli,record,expected=0,limit=240):
    args=cli.split()
    assert args[0].endswith('.py') and (root/args[0]).is_file()
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',
               OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],env=env,cwd=root,
                          capture_output=True,timeout=limit)
    out=result.stdout.decode('utf8','replace').strip()
    err=result.stderr.decode('utf8','replace').strip()
    print(args[0],result.returncode,out[:190],err[-180:],flush=True)
    if result.returncode!=expected:
        raise RuntimeError(cli,out[-400:],err[-1000:])
    record.append(dict(command=cli,exit=result.returncode,stdout=sha(result.stdout),stderr=sha(result.stderr)))
    return out,err


def inputs_after(root,original):
    paths={}
    for p in root.rglob('*'):
        if p.is_file():paths[p.relative_to(root).as_posix()]=checksum(p)
    changed=[k for k,h in original.items() if paths.get(k)!=h]
    assert not changed,(len(changed),changed[:3])
    return len(paths)-len(original)


def run(base,i,handler):
    with TemporaryDirectory(prefix=f"移 {i} ",dir=base) as tmp:
        root=Path(tmp)
        original,receipt=extract(i,root)
        print(i,receipt['zip'],len(original),flush=True)
        log=[]
        result=handler(i,root,log)
        receipt.update(commands=log,evidence=result,added=inputs_after(root,original))
        assert checksum(PUBLIC/receipt["zip"])==receipt["sha256"]
    assert not root.exists()
    return receipt


def environment():
    return dict(python=platform.python_version(),packages={k:version(k) for k in ['torch','numpy','pillow']},
                system=platform.system(),code=checksum(Path(__file__)),input=PIN)
