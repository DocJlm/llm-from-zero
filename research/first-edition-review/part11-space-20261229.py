"""Toggle only the listed, pushed copies in a non-cone sparse author checkout."""
from pathlib import Path
from hashlib import sha256
from importlib import import_module
import ctypes
import os
import re
import stat
import subprocess
import sys
import time

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='de382163b3a34656085da2845ded018fe57f3e3f'
MIN_BYTES=65536
CHART=SELF.with_suffix('.txt')
ARCHIVE=import_module('archived-records-20261229')
WORKBOOK=import_module('workbook-space-20261227')
START='# old-reader-inputs-v1 '
END='# end-old-reader-inputs-v1'
RULES=ROOT/'.git/info/sparse-checkout'
git=ARCHIVE.git


def allowed(n):
    return (re.fullmatch(r'(?:labs/(?:9[4-9]|1[0-6]\d)-[a-zA-Z0-9_.-]+|research/first-edition-review)/[-a-zA-Z0-9_./]+\.(json|jsonl|png|npz|bin|csv|tsv|gz|npy)',n)
            and '..' not in n and '//' not in n and not ARCHIVE.allowed(n) and not WORKBOOK.eligible(n)
            and not re.search('2026122[6789]|/reader-|/retired-|/part(?:0[1-9]|1[012])[^/]*-',n))


def remote(head):
    assert git('remote','get-url','origin').decode().strip()==WORKBOOK.REMOTE
    assert git('branch','--show-current').strip()==b'main'
    assert git('merge-base','--is-ancestor',PIN,head)==b''
    assert git('ls-remote','--exit-code','origin','refs/heads/main').split()==[head.encode(),b'refs/heads/main']


def safe(p):
    assert p.is_relative_to(ROOT) and p.resolve(strict=True)==p and not p.is_symlink()
    info=p.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
            not (getattr(info,'st_file_attributes',0)&(0x1|0x2|0x4|0x200|0x400|0x4000)))


def allocated(p):
    if os.name!='nt':return p.stat().st_blocks*512
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    size=kernel.GetCompressedFileSizeW
    size.restype=ctypes.c_uint32
    size.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_uint32)]
    high=ctypes.c_uint32()
    low=size(str(p),ctypes.byref(high))
    assert low!=0xffffffff and high.value==0
    return ((low+4095)//4096)*4096


def proposal():
    assert not CHART.exists() and git('rev-parse','HEAD').decode().strip()==PIN
    before=git('ls-files','--stage','-t','--debug','-z')
    # Keep direct site, packaging and test references, including fixture basenames.
    refs=git('grep','-I','-h','-e','.',PIN,'--','tests/*.mjs','scripts/*.py','scripts/*.mjs',
             'docs/.vitepress/*.js','docs/.vitepress/*.mjs','docs/.vitepress/*.vue')
    names=[]
    for m in re.finditer(rb'(?:^|\n)H 100644 [0-9a-f]{40} 0\t([^\x00]+)\x00(?:  [^\n]+\n){4}  size: (\d+)\tflags:',before):
        n=m[1].decode()
        if int(m[2])<MIN_BYTES or not allowed(n):continue
        p=ROOT/n
        if p.name.encode() in refs or n.encode() in refs:continue
        if safe(p) and p.stat().st_mtime<time.time()-72*3600:names.append(n)
    assert len(names)>0
    with CHART.open('x',encoding='utf8',newline='\n') as f:
        f.writelines(n+'\n' for n in sorted(names))


def index():
    return {p:(meta[0],meta.split()[2]) for meta,p in (r.split('\t',1) for r in git('ls-files','--stage','-t','-z').decode().strip('\0').split('\0'))}


def compare(names,tracked,hidden):
    total=physical=0
    for pos in range(0,len(names),12):
        group=names[pos:pos+12]
        raw=git('cat-file','--batch',data=''.join(PIN+':'+k+'\n' for k in group).encode())
        start=0
        for k in group:
            end=raw.index(b'\n',start)
            oid,kind,length=raw[start:end].split()
            assert (('S' if hidden else 'H'),oid.decode())==tracked[k] and kind==b'blob'
            start=end+1
            data=raw[start:start+int(length)]
            assert len(data)==int(length) and int(length)>=MIN_BYTES
            total+=int(length)
            start+=int(length)+1
            p=ROOT/k
            assert p.resolve()==p and not p.is_symlink()
            if hidden:assert not os.path.lexists(p),k
            else:
                assert safe(p) and p.read_bytes()==data,k
                physical+=allocated(p)
        assert start==len(raw)
    return total,physical


def run(action):
    os.chdir(ROOT)
    assert action in ('plan','open','close','check')
    assert git('config','--bool','core.sparseCheckout').strip()==b'true'
    assert git('config','--bool','core.sparseCheckoutCone').strip()==b'false'
    assert RULES.resolve(strict=True)==RULES and not RULES.is_symlink()
    if action=='plan':proposal()
    names=CHART.read_text('utf8').splitlines()
    assert names==sorted(set(names)) and names and all(allowed(n) for n in names)
    head=git('rev-parse','HEAD').decode().strip()
    tree=git('rev-parse','HEAD^{tree}')
    assert git('write-tree')==tree and not git('ls-files','--unmerged')
    original=RULES.read_text('utf8').splitlines()
    lines=['!/'+n for n in names]
    block=[START+ARCHIVE.fingerprint(lines),*lines,END]
    hidden=END in original
    assert original[0]=='/*' and sum(r.startswith(START) for r in original)==original.count(END)==int(hidden)
    if hidden:
        i=original.index(END)+1-len(block)
        assert original[i:i+len(block)]==block
        after=original[:i]+original[i+len(block):]
    else:
        assert not set(lines).intersection(original)
        after=original[:1]+block+original[1:]
    before=index()
    size,disk=compare(names,before,hidden)
    print('hidden' if hidden else 'present',len(names),size,'bytes',disk,'allocated','chart',sha256(CHART.read_bytes()).hexdigest(),flush=True)
    if action in ('plan','check'):return
    assert hidden==(action=='open')
    if action=='close':
        remote(head)
        assert git('show','HEAD:'+CHART.relative_to(ROOT).as_posix())==CHART.read_bytes()
        assert not git('status','--porcelain','--untracked-files=normal')
    assert git('rev-parse','HEAD').decode().strip()==head and git('write-tree')==tree
    assert not git('diff','--name-only','HEAD') and RULES.read_text('utf8').splitlines()==original
    assert not any((ROOT/n).is_symlink() for n in names)
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(after)+'\n').encode())
    assert RULES.read_text('utf8').splitlines()==after
    now=index()
    assert before.keys()==now.keys() and {n for n in before if before[n]!=now[n]}==set(names)
    assert compare(names,now,not hidden)[0]==size
    assert git('rev-parse','HEAD').decode().strip()==head and git('write-tree')==tree and not git('diff','--name-only','HEAD')
    print(action,'verified',head,len(names),size,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(sys.argv[1])
