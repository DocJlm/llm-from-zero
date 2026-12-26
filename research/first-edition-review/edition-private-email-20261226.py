"""Compare the commit contact with repository bytes, keeping private addresses out of receipts."""
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
from zipfile import BadZipFile
import os
import re
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

step=import_module('rehearsal-update-20261226')
trial=step.trial
git=trial.git
scan=step.history.scan
PREVIOUS='8741b158bc61531d985d8ae767f629b5fade7f3a'
SOURCE='e7d1a4669a9b238459cefa58621b19b21c571955'
USER='DocJlm'
ACCOUNT=161967177
MASK=f'{ACCOUNT}+{USER}@users.noreply.github.com'.encode()
SELF=Path(__file__).resolve()
BASE_REPORT=HERE/'rehearsal-update-20261226.json'


def contact():
    name,mail=git(ROOT,'log','-1','--format=%an%x00%ae',SOURCE).rstrip(b'\n').split(b'\0')
    assert name==USER.encode() and mail.isascii() and mail.count(b'@')==1
    assert b' ' not in mail and mail.lower()!=MASK.lower()
    return mail


def needles(mail):
    local,domain=mail.lower().decode('ascii').split('@')
    return {enc:(local.encode(enc),tuple((local+sep+domain).encode(enc)
                for sep in ('@','%40','&#64;','&#x40;',r'\u0040')))
            for enc in ('utf8','utf-16le','utf-16be')}


def matched(raw,targets):
    lower=raw.lower()
    return any(piece in lower and any(v in lower for v in forms) for piece,forms in targets.values())


def validate(repo,metadata,expected):
    rows=git(repo,'log','--reverse','--format=%H%x00%an%x00%ae%x00%cn%x00%ce',metadata).splitlines()
    ids=[]
    for row in rows:
        oid,a,am,c,cm=row.split(b'\0')
        assert a==c==USER.encode() and am==cm==expected
        ids.append(oid.decode())
    assert len(set(ids))==len(rows)
    return ids


def profile(target,folder):
    for key in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'):
        assert key not in os.environ
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')
    assert read(BASE_REPORT)['history']['tip']==PREVIOUS
    repo=target/'receiver.git'
    assert git(repo,'rev-parse',step.REF).decode().strip()==PREVIOUS
    assert not git(repo,'remote') and folder.parent==target.parent
    folder.mkdir()
    address=contact()
    targets=needles(address)
    translated=validate(repo,PREVIOUS,address)
    assert len(translated)==1761 and len(validate(ROOT,SOURCE,address))==1762
    names=defaultdict(set)
    steps=step.history.transitions(git(repo,*step.history.RAW[:-1],PREVIOUS))
    assert [r for r,_ in steps]==translated
    for _,changes in steps:
        for n,_,_,_,h in changes:
            if h!=trial.ZERO:
                names[h].add(n)
    assert not any(matched(p.encode(),targets) for group in names.values() for p in group)
    tree=step.files(repo,PREVIOUS)
    current={h for _,h in tree.values()}
    data=git(repo,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',
             data=('\n'.join(sorted(names))+'\n').encode())
    sizes={h:int(n) for h,k,n in map(str.split,data.decode().splitlines()) if k=='blob'}
    assert sizes.keys()==names.keys() and current<=sizes.keys()
    scan.ROOT=scan.inv.ROOT=repo
    listings=dict(commits=translated,blobs=sizes,active={n:h for n,(_,h) in tree.items()})
    ignored=set(read(HERE/'history-projection-20261226.json')['bytes']['invalid_zip_outer_only'])
    malformed=set()
    counter=Counter()
    found=defaultdict(set)

    def visit(raw,trail):
        nonlocal remaining
        outer=not trail
        counter[kind if outer else 'members']+=1
        counter['stored_bytes' if outer else 'inner_bytes']+=len(raw)
        if kind=='commit':
            head,message=raw.split(b'\n\n',1)
            assert head.count(b'<'+address+b'>')==2
            if matched(message,targets):
                found['message'].add(h)
            return
        if matched(raw,targets):
            found['active' if h in current else 'superseded'].add(h)
        fmt=scan.archive_type([trail[-1]] if trail else names[h],raw)
        if not fmt:
            return
        assert len(trail)<7
        counter[fmt]+=1
        try:
            for name,n,body in scan.entries(fmt,raw):
                assert not matched(name.encode(),targets)
                remaining-=n
                assert remaining>=0 and n==len(body)
                visit(body,trail+(name,))
        except BadZipFile:
            assert h in ignored and not trail
            malformed.add(h)

    for h,kind,data in scan.batch(folder,listings):
        remaining=2*1024**3
        visit(data,())
        if kind=='blob' and counter['blob']%2500==0:
            write(folder/'progress.json',dict(counts=dict(counter),match_counts={k:len(v) for k,v in found.items()}))
        del data
    assert ignored==malformed and counter['blob']==len(sizes)
    assert counter['commit']==len(translated)
    write(folder/'mail-matches.json',{k:sorted(v) for k,v in found.items()})
    result=dict(check=digest(SELF),scanner=digest(Path(scan.__file__)),reference=digest(BASE_REPORT),
                commit=PREVIOUS,files=len(tree),active_objects=len(current),checked=dict(counter),
                malformed_outer_only=sorted(malformed),known_address_metadata_fields=2*len(translated),
                matches={k:len(v) for k,v in found.items()},no_upload=True)
    write(folder/'coverage.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('REHEARSAL_DIR NEW_PRIVATE_DIR, enable assertions')
    profile(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
