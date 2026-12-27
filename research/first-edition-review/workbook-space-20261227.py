"""Temporarily materialize the book ZIPs or return backed-up ones to sparse checkout.

This is for an existing non-cone sparse author checkout. It never changes a
tracked path in Git, removes untracked data or touches the reference cache.
"""
import argparse
from hashlib import sha1, sha256
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SCOPE='docs/public/labs'
RULE='!/'+SCOPE+'/**/*.zip'
REMOTE='https://github.com/DocJlm/llm-from-zero.git'


def manage(root,action):
    def git(*args,data=None):
        return subprocess.check_output(['git','-c','maintenance.auto=false',*args],cwd=root,input=data)

    def state():
        listing=git('ls-files','-t','-z').decode().split('\0')[:-1]
        assert all(x[:2] in {'S ','H '} for x in listing)
        return {r[2:] for r in listing if r.startswith('S ')}

    assert git('config','--bool','core.sparseCheckout').strip()==b'true'
    assert git('config','--bool','core.sparseCheckoutCone').strip()==b'false'
    rules=root/git('rev-parse','--git-path','info/sparse-checkout').decode().strip()
    lines=rules.read_text('utf8').splitlines()
    assert lines[0]=='/*' and lines.count(RULE)<=1
    assert all(not x.startswith('!/'+SCOPE+'/') or x==RULE for x in lines)
    assert RULE not in lines or lines[-1]==RULE
    hiding=action=='close'
    assert action in ('close','open','check')
    if action!='check':
        assert hiding==(RULE not in lines),'ZIPs already in this mode'
    head=git('rev-parse','HEAD').decode().strip()
    if hiding:
        assert git('remote','get-url','origin').decode().strip()==REMOTE
        assert git('branch','--show-current').strip()==b'main'
        remote=git('ls-remote','--exit-code','origin','refs/heads/main').split()
        assert remote==[head.encode(),b'refs/heads/main'],'push main first'
    wanted={}
    for row in git('ls-tree','-rz',head,'--',SCOPE).split(b'\0')[:-1]:
        info,key=row.split(b'\t',1)
        if not key.endswith(b'.zip'):
            continue
        mode,kind,oid=info.split()
        assert mode==b'100644' and kind==b'blob'
        wanted[key.decode()]=oid.decode()
    before=state()
    assert wanted and (before.intersection(wanted)==(set(wanted) if RULE in lines else set()))
    assert not git('diff','--cached','--name-only',head)
    assert not git('diff','--name-only',head,'--',SCOPE)
    assert not git('ls-files','--unmerged')
    assert git('rev-parse','HEAD').decode().strip()==head
    catalog=git('cat-file','--batch-check',data=('\n'.join(wanted.values())+'\n').encode()).splitlines()
    sizes={}
    for (name,oid),result in zip(wanted.items(),catalog,strict=True):
        observed,kind,n=result.split()
        assert observed.decode()==oid and kind==b'blob'
        sizes[name]=int(n)
    def inspect(index):
        for name,oid in wanted.items():
            f=root/name
            if name in index:
                assert not f.exists() and not f.is_symlink(),name
            else:
                assert not f.is_symlink() and f.resolve(strict=True).is_relative_to(root.resolve())
                assert f.stat().st_size==sizes[name]
                h=sha1(b'blob '+str(sizes[name]).encode()+b'\0')
                with f.open('rb') as stream:
                    while piece:=stream.read(1024**2):
                        h.update(piece)
                assert h.hexdigest()==oid,name
    inspect(before)
    print('confirmed',head,len(before),len(sizes),sum(sizes.values()),flush=True)
    if action=='check':
        return
    next_rules=lines+[RULE] if hiding else lines[:-1]
    assert git('rev-parse','HEAD').decode().strip()==head and rules.read_text('utf8').splitlines()==lines
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(next_rules)+'\n').encode())
    assert rules.read_text('utf8').splitlines()==next_rules
    after=state()
    assert before.symmetric_difference(after)==set(wanted)
    assert git('rev-parse','HEAD').decode().strip()==head
    assert not git('diff','--cached','--name-only',head)
    assert not git('diff','--name-only',head,'--',SCOPE)
    inspect(after)
    manifest=''.join(f'{oid} {sizes[n]} {n}\n' for n,oid in sorted(wanted.items()))
    print(action,len(before),len(after),len(sizes),sum(sizes.values()),sha256(manifest.encode()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['check','open','close'])
    manage(ROOT,cli.parse_args().action)
