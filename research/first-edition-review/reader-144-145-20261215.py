"""Run the frozen, original CPU commands from the two current reader archives, off the checkout."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
from hashlib import sha256
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT,digest,read,write

PINS={
    '144-proof-population':('proof-population-v1.zip','PACKAGE-MANIFEST.json',121,
        'f2362c25c995dc1eed38fcc4e6507e6ef8c895aa854c4691d6d58441680d1272',
        'proof-population-online-v1/outside-check.json',
        '4ad4eefca610d743a032e6a5e8a2ef72dee830c1e5ea94f76b7f2cdc3a65544d'),
    '145-expert-cache':('expert-cache-v1.zip','MANIFEST.json',62,
        '4535cd825593afe9fa143c5e8f1714ee0f2e57906a1edf4c8627666b9b976c14',
        'expert-cache-lab-v1/portability-check.json',
        'e6b7ec20dcfe295f4e2af9b484afcaaba28b146c8418f2699ca8761be9e3c516')}

RUN="""import runpy,sys
from pathlib import Path
entry=sys.argv[1]
sys.path.insert(0,str(Path(entry).resolve().parent))
sys.argv=sys.argv[1:]
runpy.run_path(entry,run_name='__main__')
"""


def verify_public(folder):
    name,manifest,count,pin,record,raw_id=PINS[folder]
    public=ROOT/'docs/public/labs'/folder
    src=ROOT/'research'/record
    assert digest(src)==raw_id and digest(public/name)==pin
    assert read(public/'execution-summary-v1.json')['source_record_sha256']==raw_id
    lines=(public/'SHA256SUMS.txt').read_text('utf8').splitlines()
    entries=set()
    for line in lines:
        checksum,path=line.split('  ',1)
        f=(public/path).resolve()
        assert path not in entries and f.is_relative_to(public) and digest(f)==checksum
        entries.add(path)
    items=read(public/manifest)['files']
    assert len({r['path'] for r in items})==len(items)==count-1
    assert len(entries)==len(items)+7 and {manifest,name,'execution-summary-v1.json'}<=entries
    return public,items,entries,read(src)


def extract(folder,root):
    public,items,entries,source=verify_public(folder)
    name,manifest,count,pin,record,raw_id=PINS[folder]
    target=root/folder
    target.mkdir()
    prefix='' if folder.startswith('144-') else folder+'/'
    with ZipFile(public/name) as z:
        assert len(z.namelist())==count and set(z.namelist())=={prefix+v['path'] for v in items}|{prefix+manifest}
        assert sum(x.file_size for x in z.infolist())<80_000_000
        assert z.read(prefix+manifest)==(public/manifest).read_bytes()
        (target/manifest).write_bytes(z.read(prefix+manifest))
        for row in items:
            path=row['path']
            dest=(target/path).resolve()
            assert dest.is_relative_to(target) and not dest.exists() and dest.suffix not in ('.pt','.safetensors')
            body=z.read(prefix+path)
            assert sha256(body).hexdigest()==row['sha256'] and len(body)==row['bytes']
            assert body==(ROOT/'labs'/folder/path).read_bytes()
            view=path if path in entries else path+'.txt'
            assert view in entries and body==(public/view).read_bytes()
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:
                f.write(body)
    return target,source


def walk(folder):
    return {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob('*') if p.is_file()}


def commands(folder,log):
    for row in log['commands']:
        if folder.startswith('144-'):
            assert row['command'][1:4]==['-B','-X','utf8']
            args=row['command'][4:]
            bare=False
        else:
            args=[row['script'],*row['arguments']]
            bare=row['neural_imports_blocked']
        assert args[0].endswith('.py')
        assert all(not PurePosixPath(s).is_absolute() and '..' not in PurePosixPath(s).parts
                   and ':' not in s and '\\' not in s for s in args)
        yield row['label'],args,bare,row['exit_code']


def run(root,python):
    assert __debug__ and not root.is_relative_to(ROOT)
    root.mkdir()
    env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONNOUSERSITE':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    data={}
    for folder in PINS:
        work,log=extract(folder,root)
        rows=[]
        for label,args,bare,status in commands(folder,log):
            plain=['-S'] if bare else []
            call=[str(python),'-I','-B','-X','utf8',*plain,'-c',RUN,*args]
            if bare:
                check=call[:call.index('-c')]+['-c',"import importlib.util;assert importlib.util.find_spec('torch') is None"]
                subprocess.run(check,check=True,env=env,cwd=work,timeout=30)
            if label=='overwrite':
                before=walk(work/'outside-data')
                assert len(before)==6
            proc=subprocess.run(call,cwd=work,env=env,capture_output=True,timeout=240)
            (root/(folder+'-'+label+'.log')).write_bytes(proc.stdout+proc.stderr)
            print(folder,label,proc.returncode,flush=True)
            assert proc.returncode==status==int(label=='overwrite'),(label,proc.stderr[-240:])
            if label=='overwrite':
                assert b'Output exists' in proc.stderr and walk(work/'outside-data')==before
            rows.append(dict(label=label,args=args,exit=proc.returncode,without_site_packages=bare,
                             overwrite_preserved=len(before) if label=='overwrite' else None))
        assert len(rows)==10
        data[folder]=rows
    version=subprocess.check_output([str(python),'-I','-B','-c',
        "import sys,torch;print(sys.version.split()[0],torch.__version__)"],env=env,cwd=root,text=True)
    write(root/'run.json',dict(runner=digest(Path(__file__)),python_torch=version.strip(),runs=data))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(strict=True))
