"""Materialize the lab downloads and large results, or return backed-up copies to sparse checkout.

This is for an existing non-cone sparse author checkout. It never changes a
tracked path in Git, removes untracked data or touches the reference cache.
"""
import argparse
from hashlib import sha1, sha256
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SCOPE='docs/public/labs'
RULE='!/'+SCOPE+'/**/*.zip'
REMOTE='https://github.com/DocJlm/llm-from-zero.git'
MARKER='# workbook-space-v2 '
MIN_BYTES=32768


def eligible(name):
    if not re.fullmatch(r'[A-Za-z0-9_./-]+',name):
        return False
    if name.startswith(SCOPE+'/'):
        return Path(name).suffix in {'.json','.jsonl','.txt','.flac','.rgb','.wav','.png','.f32'}
    return bool(re.fullmatch(r'labs/[^/]+/(?:outputs|results|runtime-results|reference-run|runs)/'
                             r'.*\.(?:json|jsonl|csv|png|wav|npz|txt|f32le|npy|pt)',name))


def exclusions(names):
    # Record exact files. Never replace an older rule or exclude new untracked work.
    rules=['!/'+name for name in sorted(names)]
    fingerprint=sha256(''.join(line+'\n' for line in rules).encode()).hexdigest()
    return [MARKER+fingerprint,*rules,RULE]


def split_rules(lines):
    assert lines[0]=='/*' and lines.count(RULE)<=1
    assert RULE not in lines or lines[-1]==RULE
    extra=set()
    markers=[i for i,line in enumerate(lines) if line.startswith(MARKER)]
    if markers:
        pos,=markers
        extra={line[2:] for line in lines[pos+1:-1]}
        assert all(eligible(name) for name in extra)
        assert lines[pos:]==exclusions(extra)
        base=lines[:pos]
    else:
        base=lines[:-1] if RULE in lines else lines
    assert all(not line.startswith('!/'+SCOPE+'/') for line in base)
    return base,extra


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
    base,prior=split_rules(lines)
    hiding=action in ('close','extend')
    assert action in ('close','open','check','extend')
    if action=='extend':
        assert lines==base+[RULE],'expected ZIP-only checkout'
    elif action!='check':
        assert hiding==(RULE not in lines),'ZIPs already in this mode'
    head=git('rev-parse','HEAD').decode().strip()
    if hiding:
        assert git('remote','get-url','origin').decode().strip()==REMOTE
        assert git('branch','--show-current').strip()==b'main'
        remote=git('ls-remote','--exit-code','origin','refs/heads/main').split()
        assert remote==[head.encode(),b'refs/heads/main'],'push main first'
    before=state()
    wanted={}
    zips=set()
    for row in git('ls-tree','-rz',head,'--',SCOPE,'labs').split(b'\0')[:-1]:
        info,key=row.split(b'\t',1)
        name=key.decode()
        if name.startswith(SCOPE+'/') and name.endswith('.zip'):
            zips.add(name)
        elif name not in prior and not (hiding and name not in before and eligible(name)):
            continue
        mode,kind,oid=info.split()
        assert mode==b'100644' and kind==b'blob'
        wanted[name]=oid.decode()
    assert zips and prior<=wanted.keys()
    assert before.intersection(wanted)==(zips|prior if RULE in lines else set())
    assert not git('diff','--cached','--name-only',head)
    assert not git('diff','--name-only',head,'--',SCOPE,'labs')
    assert not git('ls-files','--unmerged')
    assert git('rev-parse','HEAD').decode().strip()==head
    catalog=git('cat-file','--batch-check',data=('\n'.join(wanted.values())+'\n').encode()).splitlines()
    sizes={}
    for (name,oid),result in zip(wanted.items(),catalog,strict=True):
        observed,kind,n=result.split()
        assert observed.decode()==oid and kind==b'blob'
        if name in zips or name in prior or int(n)>=MIN_BYTES:
            sizes[name]=int(n)
    wanted={name:wanted[name] for name in sizes}
    extra=set(wanted)-zips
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
    print('zips',len(zips),sum(sizes[n] for n in zips),
          'extra',len(extra),sum(sizes[n] for n in extra),flush=True)
    if action=='check':
        return
    next_rules=base+exclusions(extra) if hiding else base
    if hiding:
        assert not git('diff','--cached','--name-only',head)
        assert git('ls-remote','--exit-code','origin','refs/heads/main').split()==remote
    assert git('rev-parse','HEAD').decode().strip()==head and rules.read_text('utf8').splitlines()==lines
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(next_rules)+'\n').encode())
    assert rules.read_text('utf8').splitlines()==next_rules
    after=state()
    assert before.symmetric_difference(after)==(extra if action=='extend' else set(wanted))
    assert git('rev-parse','HEAD').decode().strip()==head
    assert not git('diff','--cached','--name-only',head)
    assert not git('diff','--name-only',head,'--',SCOPE,'labs')
    inspect(after)
    manifest=''.join(f'{oid} {sizes[n]} {n}\n' for n,oid in sorted(wanted.items()))
    print(action,len(before),len(after),len(sizes),sum(sizes.values()),sha256(manifest.encode()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['check','open','close','extend'])
    manage(ROOT,cli.parse_args().action)
