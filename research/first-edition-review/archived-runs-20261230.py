"""Hide six frozen evidence directories only after checking the pushed author revision."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import os
import sys

base=import_module('part11-space-20261229')
ROOT=base.ROOT
git=base.git
PIN='b54410ea9a35252ab8f03f22986dd3d20f416eee'
DIRS=['labs/94-task-state/results/development-v1','labs/95-trust-boundaries/results/development-v1',
      *[f'research/first-edition-review/part16-lab{i}' for i in range(110,114)]]
BLOCK=['# archived-local-runs-v1',*['!/'+p+'/' for p in DIRS],'# end-archived-local-runs-v1']
ALL='6fde313579631a1f9f4e255276a6f697ff30a625189536633f823ba7f0e09d8d'
VISIBLE='69bcda536226737cc7dac52772a8ef0a49304b8a48b5652453620e9d7878a38a'


def signature(paths,index):
    return sha256(''.join(index[n][1]+'  '+n+'\n' for n in paths).encode()).hexdigest()


def verify(index,hidden):
    roots=tuple(p+'/' for p in DIRS)
    items=sorted(n for n in index if n.startswith(roots))
    assert len(items)==6348 and signature(items,index)==ALL
    assert all(index[p][0] in ('H','S') for p in items)
    active=[p for p in items if index[p][0]=='H']
    if hidden:assert not active
    else:assert len(active)==3727 and signature(active,index)==VISIBLE
    size=disk=0
    saved=git('cat-file','--batch',data=''.join(index[k][1]+'\n' for k in active).encode())
    start=0
    for name in items:
        p=ROOT/name
        if index[name][0]=='S':
            assert not os.path.lexists(p),name
            continue
        assert base.safe(p) and p.is_relative_to(ROOT)
        raw=p.read_bytes()
        end=saved.index(b'\n',start)
        oid,kind,length=saved[start:end].split()
        assert oid.decode()==index[name][1] and kind==b'blob' and int(length)==len(raw)
        start=end+1
        assert saved[start:start+len(raw)]==raw,name
        start+=len(raw)+1
        size+=len(raw)
        disk+=base.allocated(p)
    assert start==len(saved)
    print('visible',len(active),'bytes',size,'allocated',disk,flush=True)
    return set(active)


def run(action):
    if not __debug__ or action not in ('check','close','open'):raise ValueError('check, close or open with assertions')
    os.chdir(ROOT)
    rules=base.RULES
    assert rules.resolve(strict=True)==rules and not rules.is_symlink()
    assert git('config','--bool','core.sparseCheckout').strip()==b'true'
    assert git('config','--bool','core.sparseCheckoutCone').strip()==b'false'
    lines=rules.read_text('utf8').splitlines()
    hidden=BLOCK[0] in lines
    assert lines[0]=='/*' and all(lines.count(x)==int(hidden) for x in BLOCK)
    if hidden:
        i=lines.index(BLOCK[0])
        assert lines[i:i+len(BLOCK)]==BLOCK
        target=lines[:i]+lines[i+len(BLOCK):]
    else:
        target=lines[:1]+BLOCK+lines[1:]
    head=git('rev-parse','HEAD').decode().strip()
    assert not git('merge-base','--is-ancestor',PIN,head)
    assert not git('diff','--name-only',PIN,head,'--',*DIRS)
    assert not git('ls-files','--unmerged')
    assert not git('ls-files','--others','-z','--',*DIRS)
    tree=git('rev-parse','HEAD^{tree}')
    assert git('write-tree')==tree
    before=base.index()
    active=verify(before,hidden)
    if action=='check':return
    assert hidden==(action=='open')
    if action=='close':
        base.remote(head)
        assert git('show','HEAD:'+Path(__file__).resolve().relative_to(ROOT).as_posix())==Path(__file__).read_bytes()
    assert not git('status','--porcelain','--untracked-files=normal')
    assert git('rev-parse','HEAD').decode().strip()==head and git('write-tree')==tree
    assert rules.read_text('utf8').splitlines()==lines and not git('diff','--name-only','HEAD')
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(target)+'\n').encode())
    assert rules.read_text('utf8').splitlines()==target
    after=base.index()
    final=verify(after,not hidden)
    assert before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}==active|final
    assert git('write-tree')==tree and git('rev-parse','HEAD').decode().strip()==head
    assert not git('status','--porcelain','--untracked-files=normal')
    print(action,head,len(active|final),flush=True)


if __name__=='__main__':
    run(sys.argv[1])
