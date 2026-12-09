"""Verify a first-edition lab archive before running the course's own code from the unpacked files."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def write(file, value):
    file.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,allow_nan=False)+'\n').encode())


def unpack(name, directory, test_path):
    assert not sys.flags.optimize
    public=ROOT/'docs/public/labs'/name
    for line in (public/'SHA256SUMS.txt').read_text().splitlines():
        h,n=line.split()
        assert Path(n).name==n and digest(public/n)==h
    archive,=public.glob('*.zip')
    files={}
    with ZipFile(archive) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for entry in z.namelist():
            dest=(directory/entry).resolve()
            assert dest.is_relative_to(directory.resolve())
            raw=z.read(entry)
            if entry!='START.txt':
                assert raw==(ROOT/entry).read_bytes(),entry
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:
                f.write(raw)
            files[entry]=digest(dest)
    lab=directory/'labs'/name
    tests=subprocess.run([sys.executable,'-B','-S','-X','utf8','-m','unittest','discover','-s',str(lab),'-p',test_path,'-v'],
                         cwd=directory,capture_output=True,timeout=40)
    assert tests.returncode==0 and tests.stderr.strip().endswith(b'OK'),tests.stderr[-600:]
    checks=[s.split(' ')[0] for s in tests.stderr.decode('utf8').splitlines() if s.endswith(' ... ok')]
    assert len(checks)==6,checks
    return lab,dict(archive_sha256=digest(archive),members=files,tests=checks,helper_sha256=digest(Path(__file__)))


def refuse_overwrite(cmd, cwd, out):
    before={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file()}
    proc=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=30)
    assert proc.returncode!=0 and b'FileExistsError' in proc.stderr
    assert before=={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file()}
    return True
