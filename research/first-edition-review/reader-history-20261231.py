"""Project all changes since the 30 December site, then receive the complete history offline."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import shutil
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, digest, read, write

previous=import_module('reader-delivery-20261230-delta')
receipt=read(HERE/'reader-delivery-20261230.json')
companion,base,prior,run=previous.companion,previous.base,previous.prior,previous.run
m,git,trial=previous.m,previous.git,previous.trial
SELF=Path(__file__).resolve()
PIN='ca3a73f2f188a60ae1df8db1a4be478d9fac62c8'
FIRST=previous.PIN
START=receipt['update']['candidate']
COUNT=11
EXPECTED=2292


def restore(work):
    view=run.reopen(work)
    if not (work/'screened.json').exists():
        base.recover(view)
    view,repo=base.reopen(work)
    previous.earlier(view,repo)
    old=work/'continuation.json'
    earlier=read(old) if old.exists() else previous.append(view,repo)
    assert earlier=={k:receipt['update'][k] for k in earlier} and receipt['released']
    assert earlier['candidate']==START and earlier['program']==digest(previous.SELF)
    assert not receipt['uploaded']
    return view,repo


def check_inputs(repo):
    # The two revised installer sets and all 221 archives are unchanged in this interval.
    for path in ['docs/public/labs','scripts/pages-downloads.json','docs/public/notices']:
        for name in git(ROOT,'diff','--name-only',FIRST,PIN,'--',path).decode().splitlines():
            assert name in {'docs/public/labs/chime-blocks/chime-blocks-origin.txt',
                            'docs/public/labs/study-controls/study-controls-origin.txt'}
    assert not git(ROOT,'diff','--name-only',FIRST,PIN,'--','docs/public/labs/*.zip')
    check=read(HERE/'application-edition-20261227-field.json')
    script=previous.SELF.relative_to(ROOT).as_posix()
    raw=git(ROOT,'show',PIN+':'+script)
    assert raw==previous.SELF.read_bytes()
    assert sha256(raw).hexdigest()==receipt['update']['program']
    path='labs/96-assistant-delivery/tests/run_http_lifecycle.py'
    test=git(repo,'show',START+':'+path)
    assert sha256(test).hexdigest()==check['test'] and test==git(ROOT,'show',PIN+':'+path)
    # This is a bytes comparison quoting the earlier test's assignment, not a new credential.
    assert raw.splitlines()[45].strip()==b'assert case.splitlines()[68].strip()=='+repr(test.splitlines()[68].strip()).encode()
    return dict(paths=[script],member=[],hits=[['literal_assignment',46]])


def append(view,repo):
    work=repo.parent
    items=run.h.his.transitions(git(ROOT,*run.h.his.RAW[:-1],FIRST+'..'+PIN))
    assert len(items)==COUNT and items[-1][0]==PIN
    original=run.p.step.files(ROOT,FIRST)
    active=run.p.step.files(repo,START)
    parent=run.p.repo.reachable(repo,START)
    blocked,_=run.h.verify.verify()
    assert len(blocked)==34 and trial.summary(parent)==receipt['update']['reachable']
    match=check_inputs(repo)
    pat=m.fields.patterns(view)
    ids={}
    handoffs={k for _,steps in items for name,_,_,_,k in steps if name=='HANDOFF.md'}
    extra=0
    with TemporaryDirectory(dir=work) as temp:
        files,stats=trial.delta(Path(temp),items,{},blocked)
        assert read(Path(temp)/'delta-fields.json')==[match]
        assert stats['objects']==stats['statuses']==68 and stats['members']==0
        assert stats['field_files']==1 and stats['new_handoffs']==2 and stats['mentions']==76
        assert stats['bytes']==3842169
        for h,path in files.items():
            raw=path.read_bytes()
            data,n=m.fields.redact(raw,pat)
            assert n==int(h in handoffs)
            assert not m.fields.matches(data,pat) and not m.scan.windows(data)[1]
            extra+=n
            ids[h]=m.emit(repo,'blob',data) if h in handoffs else m.scan.git_id('blob',data)
    assert extra==len(handoffs)==2 and {k for k,v in ids.items() if k!=v}==handoffs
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
               additional=extra,packages=receipt['update']['packages'],field=match,previous=receipt['update']['program'],uploaded=False)
    write(work/'latest.json',trace)
    print('checked appended commits',right,len(live),extra_types,flush=True)
    return trace


def isolation(dest):
    assert dest.resolve(strict=True)==dest and not git(dest,'remote')
    assert not any(os.path.lexists(dest/'objects/info'/f) for f in ('alternates','http-alternates'))
    assert not list((dest/'objects/pack').glob('*.promisor'))
    assert not (dest/'shallow').exists()
    for key in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'):
        assert key not in os.environ


def receive(work,repo,record):
    head=record['candidate']
    live=run.p.repo.reachable(repo,head)
    assert trial.summary(live)==record['reachable']
    assert shutil.disk_usage(work).free>24_000_000_000
    dest=work/'incoming.git'
    logs=work/'transfer'
    logs.mkdir(exist_ok=True)
    dest.mkdir()
    git(dest,'init','--quiet','--bare','--initial-branch=edition')
    isolation(dest)
    assert not trial.inventory(dest) and not git(dest,'for-each-ref')
    # Stream one non-thin pack directly to the new repository, with a single copy on disk.
    print('full pack',len(live),head,flush=True)
    with (logs/'pack.log').open('xb') as pout,(logs/'receive.log').open('xb') as rout:
        with subprocess.Popen(['git','--no-replace-objects','pack-objects','--stdout','--revs','--threads=2',
                               '--window-memory=64m','--progress'],cwd=repo,stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=pout) as sender:
            sender.stdin.write((head+'\n').encode())
            sender.stdin.close()
            with subprocess.Popen(['git','--no-replace-objects','index-pack','--stdin','--strict','--threads=2','-v'],
                                  cwd=dest,stdin=sender.stdout,stdout=subprocess.PIPE,stderr=rout) as receiver:
                sender.stdout.close()
                result=receiver.communicate()[0]
            assert sender.wait()==receiver.returncode==0
    pack,=(dest/'objects/pack').glob('*.pack')
    assert result.decode().split()==['pack',pack.stem.removeprefix('pack-')]
    for file in (pack,pack.with_suffix('.idx')):
        assert file.stat().st_nlink==1 and not file.is_symlink()
    with pack.open('rb') as f:
        header=f.read(12)
    assert header[:4]==b'PACK' and int.from_bytes(header[8:12],'big')==len(live)
    print('received',pack.stat().st_size,flush=True)
    isolation(dest)
    # Compare every ID, kind and size before installing the only ref.
    inventory=trial.inventory(dest)
    assert inventory.keys()==live
    counts=Counter(kind for kind,_ in inventory.values())
    assert counts['commit']==record['commits'] and sum(counts.values())==len(live)
    assert not git(dest,'for-each-ref')
    git(dest,'update-ref',run.p.a.anchor,head,trial.ZERO)
    assert git(dest,'rev-list','--count','HEAD').decode().strip()==str(record['commits'])
    assert run.p.repo.reachable(dest,head)==live
    assert run.p.step.files(dest,head)==run.p.step.files(repo,head)
    assert git(dest,'rev-parse','HEAD^{tree}').decode().strip()==record['tree']
    git(dest,'fsck','--strict','--full','--no-dangling',head)
    isolation(dest)
    with pack.open('rb') as f:
        checksum=sha256()
        for data in iter(lambda:f.read(4<<20),b''):checksum.update(data)
    result=dict(**record,pack=checksum.hexdigest(),index=digest(pack.with_suffix('.idx')),
                bytes=pack.stat().st_size,packed=counts,received=len(live),strict=True,
                fullIndependent=True,borrowedBase=False,independentDelta=False)
    write(work/'update.json',result)
    print('independent reader',counts,flush=True)
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run.h.b.repo.last.shell()
    work=Path(sys.argv[1]).resolve(strict=True)
    view,repo=restore(work)
    output=work/'latest.json'
    state=read(output) if output.exists() else append(view,repo)
    assert state['private']==PIN and state['program']==digest(SELF)
    proof=work/'update.json'
    record=read(proof) if proof.exists() else receive(work,repo,state)
    assert record['candidate']==state['candidate'] and record['program']==digest(SELF)
    assert record['fullIndependent'] and not record['borrowedBase'] and not record['uploaded']
    if not (work/'selected.json').exists():
        with patch.multiple(previous,PIN=PIN,SELF=SELF):
            previous.checkout(view,Path(sys.argv[2]).resolve(strict=True),record)
    isolation(work/'incoming.git')
