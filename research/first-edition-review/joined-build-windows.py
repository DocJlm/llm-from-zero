"""Replay the Windows full build with a 3-second host and process sampler (psutil)."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Status(ctypes.Structure):
    _fields_ = [('length',ctypes.c_uint32),('load',ctypes.c_uint32)] + [
        (key,ctypes.c_uint64) for key in ('phys','free','commit','avail','virtual','availv','availx')]


def host():
    record = Status()
    record.length = ctypes.sizeof(record)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(record)):
        raise ctypes.WinError()
    return [record.avail,record.free,shutil.disk_usage('C:/').free,shutil.disk_usage('D:/').free,record.commit]


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def watch(process, file, start):
    root = psutil.Process(process.pid)
    while process.poll() is None:
        try:
            parent = root.memory_info()
            children = 0
            for item in root.children(recursive=True):
                try:
                    children += item.memory_info().private
                except psutil.Error:
                    pass
            row = [round(time.monotonic()-start,1),parent.private,parent.rss,children,*host()]
            file.write(json.dumps(row)+'\n')
            file.flush()
        except psutil.Error:
            pass
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass


def run(work,kind):
    if not __debug__ or sys.platform!='win32':
        raise RuntimeError('Use Windows with Python assertions enabled')
    assert kind in ('normal','pages')
    base = (Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews').resolve(strict=True)
    assert work.parent==base and ROOT.drive.upper()=='D:' and work.drive.upper()=='C:'
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    stamp, driver = work/(kind+'-preview.json'), HERE/'local-book-preview.mjs'
    log = work/('build-'+kind+'.log')
    samples, summary = work/(kind+'-samples.jsonl'), work/(kind+'-build-measure.json')
    assert not any(p.exists() for p in (stamp,log,samples,summary,work/kind))
    settings = dict(GOMEMLIMIT='480MiB',GOMAXPROCS='3',RAYON_NUM_THREADS='3')
    limit = 5120 if kind=='normal' else 4864
    args = ['node','--max-old-space-size='+str(limit),'--max-semi-space-size=8',
            str(driver),'build',kind,str(work),commit]
    start, when = time.monotonic(), datetime.now(timezone.utc).isoformat()
    with log.open('xb') as out, samples.open('x') as trace:
        with subprocess.Popen(args,cwd=ROOT,env={**os.environ,**settings},stdout=out,stderr=subprocess.STDOUT) as proc:
            watch(proc,trace,start)
            code = proc.wait()
    rows = [json.loads(line) for line in samples.read_text().splitlines()]
    info = dict(start=when,version=subprocess.check_output(['node','--version']).decode().strip(),commit=commit,
                mode=kind,oldMB=limit,semiMB=8,environment=settings,seconds=round(time.monotonic()-start,1),code=code,
                privateBytes=max(row[1] for row in rows),rss=max(row[2] for row in rows),
                processTreePrivateBytes=max(row[1]+row[3] for row in rows),intervalSeconds=3,samples=len(rows),
                minCommitFree=min(row[4] for row in rows),minRamFree=min(row[5] for row in rows),
                minCFree=min(row[6] for row in rows),minDFree=min(row[7] for row in rows),
                logsha=digest(log),trace=digest(samples),receipt=digest(stamp) if stamp.exists() else None)
    with summary.open('x',encoding='utf8') as file:
        json.dump(info,file,indent=2)
        file.write('\n')
    return code


def transport(work,port,linter):
    if not __debug__ or sys.platform!='win32':
        raise RuntimeError('Use Windows with Python assertions enabled')
    base = (Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews').resolve(strict=True)
    assert work.parent==base and ROOT.drive.upper()=='D:' and work.drive.upper()=='C:'
    command = [sys.executable,'-B','-X','utf8',str(HERE/'joined-book.py'),str(work),'pages',port,
               'transport',str(linter),'--split-scratch']
    log = work/'transfer-plain.log'
    trace = work/'transfer-plain-meter.jsonl'
    assert not (log.exists() or trace.exists())
    with log.open('xb') as out, trace.open('x') as f:
        start = time.monotonic()
        with subprocess.Popen(command,cwd=ROOT,stdout=out,stderr=subprocess.STDOUT) as proc:
            while True:
                sample = [round(time.monotonic()-start,2),shutil.disk_usage('C:/').free,shutil.disk_usage('D:/').free]
                f.write(json.dumps(sample)+'\n')
                f.flush()
                if proc.poll() is not None:
                    return proc.returncode
                time.sleep(.25)


if __name__=='__main__':
    folder = Path(sys.argv[1]).resolve(strict=True)
    if sys.argv[2]=='transport':
        sys.exit(transport(folder,sys.argv[3],Path(sys.argv[4]).resolve(strict=True)))
    sys.exit(run(folder,sys.argv[2]))
