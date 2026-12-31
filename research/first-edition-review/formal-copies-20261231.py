"""Put older formal-review logs, test fixtures and unpacked copies away in a sparse author tree."""
from importlib import import_module
from pathlib import Path
import os
import re
import sys

old=import_module('archived-runs-20261230')
base,ROOT,git=old.base,old.ROOT,old.git
SELF=Path(__file__).resolve()
PIN='ca3a73f2f188a60ae1df8db1a4be478d9fac62c8'
COUNT=2776
SIGNATURE='f40708d1a883ec164f011e08e5e12126759d9dbb7b36ffc0b452cc8b8d57c1d8'
BEGIN='# formal-review-copies-20261231 '+SIGNATURE
END='# end-formal-review-copies-20261231'


def eligible(path):
    if not re.fullmatch(r'research/[A-Za-z0-9_-]+-formal-v1/[A-Za-z0-9_./-]+',path):return False
    if '..' in path or '//' in path:return False
    name=path.split('/',2)[2]
    return (name.startswith(('before/','restored-package/','restored-package-v2/','restored-package-v3/','restored-package-v4/',
            'browser-artifacts/','initial-browser-artifacts/','screenshots/','browser-v1/','browser-final/','browser-probe/',
            'control-cases/','control-cases-v2/','rule-fixtures/')) or name.endswith(('.log','.stderr','.stdout','.status.json')))


def verify(index,names,hidden):
    assert len(names)==COUNT and names==sorted(set(names))
    assert all(eligible(p) and index[p][0]==('S' if hidden else 'H') for p in names)
    assert old.signature(names,index)==SIGNATURE
    raw=git('cat-file','--batch',data=''.join(index[p][1]+'\n' for p in names).encode())
    pos=total=disk=0
    for name in names:
        stop=raw.index(b'\n',pos)
        oid,kind,size=raw[pos:stop].split()
        assert oid.decode()==index[name][1] and kind==b'blob'
        pos=stop+1
        stop=pos+int(size)
        assert raw[stop:stop+1]==b'\n'
        dest=ROOT/name
        assert dest.is_relative_to(ROOT) and dest.resolve()==dest
        if hidden:
            assert not os.path.lexists(dest),name
        else:
            assert base.safe(dest) and dest.read_bytes()==raw[pos:stop],name
            disk+=base.allocated(dest)
        total+=int(size)
        pos=stop+1
    assert pos==len(raw)
    print('hidden' if hidden else 'present',len(names),total,'bytes',disk,'allocated',flush=True)
    return total


def run(action):
    if not __debug__ or action not in ('check','close','open'):raise ValueError('check, close or open with assertions')
    os.chdir(ROOT)
    rules=base.RULES
    assert rules.resolve(strict=True)==rules and not rules.is_symlink()
    assert git('config','--bool','core.sparseCheckout').strip()==b'true'
    assert git('config','--bool','core.sparseCheckoutCone').strip()==b'false'
    head=git('rev-parse','HEAD').decode().strip()
    assert not git('merge-base','--is-ancestor',PIN,head)
    assert not git('ls-files','--unmerged')
    tree=git('rev-parse','HEAD^{tree}')
    assert git('write-tree')==tree
    before=base.index()
    lines=rules.read_text('utf8').splitlines()
    hidden=BEGIN in lines
    assert lines[0]=='/*' and lines.count(BEGIN)==lines.count(END)==int(hidden)
    if hidden:
        i,j=lines.index(BEGIN),lines.index(END)
        block=lines[i+1:j]
        assert j-i==COUNT+1 and all(r.startswith('!/') for r in block)
        names=[r[2:] for r in block]
        target=lines[:i]+lines[j+1:]
    else:
        names=sorted(p for p,(tag,_) in before.items() if tag=='H' and eligible(p))
        block=['!/'+p for p in names]
        assert not set(block).intersection(lines)
        target=lines[:1]+[BEGIN,*block,END]+lines[1:]
    total=verify(before,names,hidden)
    if action=='check':return
    assert hidden==(action=='open')
    if action=='close':
        base.remote(head)
        assert git('show','HEAD:'+SELF.relative_to(ROOT).as_posix())==SELF.read_bytes()
    assert not git('status','--porcelain','--untracked-files=normal')
    assert git('rev-parse','HEAD').decode().strip()==head and git('write-tree')==tree
    assert rules.read_text('utf8').splitlines()==lines and not git('diff','--name-only','HEAD')
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(target)+'\n').encode())
    assert rules.read_text('utf8').splitlines()==target
    after=base.index()
    assert before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}==set(names)
    assert verify(after,names,not hidden)==total
    assert git('write-tree')==tree and git('rev-parse','HEAD').decode().strip()==head
    assert not git('status','--porcelain','--untracked-files=normal')
    print(action,head,len(names),flush=True)


if __name__=='__main__':
    run(sys.argv[1])
