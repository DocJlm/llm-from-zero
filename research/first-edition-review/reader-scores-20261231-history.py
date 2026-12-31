"""Project the post-build commits and verify only new objects in an isolated local pack."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

last=import_module('reader-history-20261231')
previous=last.previous
receipt=read(HERE/'reader-receipt-20261231.json')
companion,base,prior,run=last.companion,last.base,last.prior,last.run
m,git,trial=last.m,last.git,last.trial
SELF=Path(__file__).resolve()
PIN='7d237cdde732e7723a4e94ce1db055937200d14b'
FIRST=last.PIN
START=receipt['update']['candidate']
EXPECTED=2303
COUNT=15


def restore(work):
    view,repo=last.restore(work)
    proof=work/'latest.json'
    initial=read(proof) if proof.exists() else last.append(view,repo)
    assert receipt['released'] and not receipt['uploaded']
    assert initial=={k:receipt['update'][k] for k in initial}
    assert initial['candidate']==START and initial['program']==digest(last.SELF)
    assert initial['private']==FIRST and initial['commits']==EXPECTED
    return view,repo


def append(view,repo):
    work=repo.parent
    items=run.h.his.transitions(git(ROOT,*run.h.his.RAW[:-1],FIRST+'..'+PIN))
    assert len(items)==COUNT and items[-1][0]==PIN
    original=run.p.step.files(ROOT,FIRST)
    active=run.p.step.files(repo,START)
    parent=run.p.repo.reachable(repo,START)
    blocked,_=run.h.verify.verify()
    assert len(blocked)==34 and trial.summary(parent)==receipt['update']['reachable']
    assert not git(ROOT,'diff','--name-only',FIRST,PIN,'--','docs/public','scripts/pages-downloads.json','labs')
    assert digest(last.SELF)==receipt['update']['program']
    pat=m.fields.patterns(view)
    ids={}
    handoffs={k for _,steps in items for name,_,_,_,k in steps if name=='HANDOFF.md'}
    extra=0
    with TemporaryDirectory(dir=work) as temp:
        files,stats=trial.delta(Path(temp),items,{},blocked)
        assert read(Path(temp)/'delta-fields.json')==[]
        assert stats['objects']==stats['statuses']==84 and stats['members']==0
        assert stats['field_files']==0 and stats['new_handoffs']==4 and stats['mentions']==152
        assert stats['bytes']==6642114
        for h,path in files.items():
            raw=path.read_bytes()
            data,n=m.fields.redact(raw,pat)
            assert n==int(h in handoffs)
            assert not m.fields.matches(data,pat) and not m.scan.windows(data)[1]
            extra+=n
            ids[h]=m.emit(repo,'blob',data) if h in handoffs else m.scan.git_id('blob',data)
    assert extra==len(handoffs)==4 and {k for k,v in ids.items() if k!=v}==handoffs
    assert not Path(temp).exists()
    person=prior.prev.source.contact()
    deny=prior.prev.source.needles(person)
    local=run.h.his.variants(run.h.his.scan.local_paths(run.h.his.source.profile()))
    git(repo,'read-tree',START)
    left,right=FIRST,START
    pairs=[]
    for rev,steps in items:
        instructions=[]
        for name,oldmode,old,mode,h in steps:
            assert not m.fields.matches(name.encode(),pat)
            assert mode=='100644' and h in ids
            assert original.get(name,('000000',trial.ZERO))==(oldmode,old)
            if name!='HANDOFF.md':assert original.get(name)==active.get(name),name
            original[name]=mode,h
            active[name]=mode,ids[h]
            instructions.append((mode+' '+ids[h]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(instructions))
        tree=git(repo,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        clean=prior.prev.last.mask.render(raw,person,right,deny,tree)
        assert raw.split(b'\n\n',1)[1]==clean.split(b'\n\n',1)[1]
        left,right=rev,m.emit(repo,'commit',clean)
        pairs.append([left,right])
    git(repo,'read-tree','--empty')
    assert original==run.p.step.files(ROOT,PIN)
    assert active==run.p.step.files(repo,right)
    live=run.p.repo.reachable(repo,right)
    initial=run.p.repo.reachable(view,run.TIP)
    # No object removed by the preceding screening may become reachable again.
    assert parent<live and not live.intersection((initial-parent)|blocked|handoffs)
    assert not live.intersection(run.p.repo.reachable(repo,base.OLD)-parent)
    extra_types=Counter()
    for oid,kind,raw in m.scan.stream(repo,sorted(live-parent)):
        assert not prior.prev.source.matched(raw,deny) and not run.h.his.matches(raw,local)
        assert not m.fields.matches(raw,pat) and not m.scan.windows(raw)[1]
        extra_types[kind]+=1
    assert extra_types['commit']==COUNT
    private=prior.prev.source.validate(ROOT,PIN,person)
    public=prior.prev.source.validate(repo,right,prior.prev.source.MASK)
    assert len(public)==len(private)==EXPECTED+COUNT and not set(private)&live
    assert list(map(list,zip(private[-COUNT:],public[-COUNT:],strict=True)))==pairs
    git(repo,'fsck','--connectivity-only','--no-dangling',right)
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    trace=dict(program=digest(SELF),source=digest(base.SELF),private=PIN,candidate=right,
               start=START,tree=tree,reachable=trial.summary(live),objects=len(live),
               commits=len(public),pairs=pairs,extended=extra_types,baseObjects=len(parent),
               table=sha256(git(repo,'show',right+':'+run.p.MANIFEST)).hexdigest(),
               blocked=len(blocked),stillAbsent=len(initial-parent),scan=stats,
               additional=extra,packages=receipt['update']['packages'],field=[],previous=receipt['update']['program'],uploaded=False)
    write(work/'score-history.json',trace)
    print('checked appended commits',right,len(live),extra_types,flush=True)
    return trace


def paired(work):
    view,repo=base.reopen(work)
    dest=view.parent/'incoming.git'
    info=dest/'objects/info/alternates'
    assert info.is_file() and not info.is_symlink()
    assert info.read_bytes()==(repo.joinpath('objects').as_posix()+'\n').encode()
    assert all(not (info.parent/key).exists() for key in ['http-alternates'])
    assert not git(dest,'remote') and not git(repo,'remote')
    return view,repo


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run.h.b.repo.last.shell()
    work=Path(sys.argv[1]).resolve(strict=True)
    view,repo=restore(work)
    path=work/'score-history.json'
    state=read(path) if path.exists() else append(view,repo)
    assert state['private']==PIN and state['program']==digest(SELF)
    with patch.multiple(previous,START=START,receipt=receipt,PIN=PIN,SELF=SELF):
        if not (work/'update.json').exists():
            previous.receive(view,repo,state)
        record=read(work/'update.json')
        assert state=={k:record[k] for k in state}
        assert record['independentDelta'] and record['borrowedBase'] and not record['fullIndependent']
        paired(work)
        if not (work/'selected.json').exists():
            previous.checkout(view,Path(sys.argv[2]).resolve(strict=True),record)
