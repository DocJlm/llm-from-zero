"""Extend the tested history, inspect both revised ZIPs, and receive the new objects in isolation."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

previous=import_module('reader-integrated-20261230-delta')
receipt=read(HERE/'reader-integrated-20261230.json')
companion=import_module('browser-notices-20261230-packs')
base=previous.base
prior=import_module('reader-seventeen-20261230-build')
run=base.run
m,git,trial=base.m,base.git,run.trial
SELF=Path(__file__).resolve()
PIN='e5d61b0f82a471cdb27e9afb97c819a031695030'
FIRST=previous.PIN
START=receipt['update']['candidate']
EXPECTED=2280
COUNT=12


def compare_packages(repo):
    # Compare the actual old reader, new author and the member-level evidence.
    shared={}
    field=read(HERE/'application-edition-20261227-field.json')
    for path in companion.PATHS:
        name=companion.PUBLIC+path
        old=git(repo,'show',START+':'+name)
        assert old==git(ROOT,'show',FIRST+':'+name)
        new=git(ROOT,'show',PIN+':'+name)
        before,after=companion.unpack(old),companion.unpack(new)
        count=companion.compare(path,before,after)
        shared[path]=dict(previous=companion.digest(old),current=companion.digest(new),unchanged=count,
                          bytes=len(new),members=len(after))
        if path==companion.STUDY:
            source,=[k for k in after if k.endswith('.tar.gz')]
            assert companion.digest(after[source])==field['source']
            key,=field['match'][0]['member']
            case=companion.provenance.files(source,after[source])[key]
            assert companion.digest(case)==field['test']
            assert case==git(ROOT,'show',PIN+':labs/96-assistant-delivery/tests/run_http_lifecycle.py')
            assert case.splitlines()[68].strip()==b'old_token = service.capability'
    assert sorted(q['unchanged'] for q in shared.values())==[4,1057]
    return shared


def earlier(view,repo):
    work=view.parent
    assert read(work/'screened.json')==receipt['recovery']
    old=work/'extension.json'
    prior_result=read(old) if old.exists() else previous.append(view,repo)
    assert prior_result=={key:receipt['update'][key] for key in prior_result}
    assert trial.summary(run.p.repo.reachable(repo,START))==prior_result['reachable']
    assert digest(previous.SELF)==prior_result['program'] and prior_result['private']==FIRST
    return prior_result


def append(view,repo):
    work=repo.parent
    items=run.h.his.transitions(git(ROOT,*run.h.his.RAW[:-1],FIRST+'..'+PIN))
    assert len(items)==COUNT and items[-1][0]==PIN
    original=run.p.step.files(ROOT,FIRST)
    active=run.p.step.files(repo,START)
    parent=run.p.repo.reachable(repo,START)
    blocked,_=run.h.verify.verify()
    assert len(blocked)==34 and trial.summary(parent)==receipt['update']['reachable']
    shared=compare_packages(repo)
    pat=m.fields.patterns(view)
    ids={}
    handoffs={k for _,steps in items for name,_,_,_,k in steps if name=='HANDOFF.md'}
    extra=0
    with TemporaryDirectory(dir=work) as temp:
        files,stats=trial.delta(Path(temp),items,{},blocked)
        assert read(Path(temp)/'delta-fields.json')==read(HERE/'application-edition-20261227-field.json')['match']
        assert stats['objects']==stats['statuses']==93 and stats['members']==1496
        assert stats['field_files']==1 and stats['new_handoffs']==4 and stats['mentions']==152
        assert stats['bytes']==8499221+len(git(ROOT,'show',PIN+':research/first-edition-review/message-refresh-20261230.py'))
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
               additional=extra,packages=shared,previous=receipt['update']['program'],uploaded=False)
    write(work/'continuation.json',trace)
    print('checked appended commits',right,len(live),extra_types,flush=True)
    return trace


def receive(view,repo,record):
    work=repo.parent
    head=record['candidate']
    live=run.p.repo.reachable(repo,head)
    old=run.p.repo.reachable(repo,START)
    assert trial.summary(live)==record['reachable'] and trial.summary(old)==receipt['update']['reachable']
    added=live-old
    assert old<live and len(added)==sum(record['extended'].values())
    print('packing reader changes from',START,len(added),flush=True)
    payload=git(repo,'pack-objects','--stdout','--no-reuse-delta','--threads=1','--window-memory=64m',
                data=('\n'.join(sorted(added))+'\n').encode())
    assert payload[:4]==b'PACK' and int.from_bytes(payload[8:12],'big')==len(added)
    dest=work/'incoming.git'
    dest.mkdir()
    git(dest,'init','--quiet','--bare','--initial-branch=edition')
    assert not trial.inventory(dest) and not git(dest,'remote')
    git(dest,'index-pack','--stdin',data=payload)
    pack,=(dest/'objects/pack').glob('*.pack')
    assert digest(pack)==sha256(payload).hexdigest() and pack.stat().st_nlink==1
    assert not (dest/'objects/info/alternates').exists() and not git(dest,'for-each-ref')
    git(dest,'verify-pack',str(pack.with_suffix('.idx')))
    records=trial.inventory(dest)
    assert records.keys()==added and not records.keys()&old
    counts=Counter()
    for oid,kind,data in m.scan.stream(dest,sorted(added)):
        assert records[oid]==(kind,len(data))
        counts[kind]+=1
    print('read independent pack',len(payload),counts,flush=True)
    with (dest/'objects/info/alternates').open('xb') as f:
        f.write((repo.joinpath('objects').as_posix()+'\n').encode())
    git(dest,'update-ref',run.p.a.anchor,head,trial.ZERO)
    assert run.p.repo.reachable(dest,head)==live
    assert run.p.step.files(dest,head)==run.p.step.files(repo,head)
    assert not git(dest,'remote') and not git(view,'remote')
    git(dest,'fsck','--connectivity-only','--no-dangling',head)
    result=dict(**record,transportBase=START,pack=digest(pack),index=digest(pack.with_suffix('.idx')),
                bytes=len(payload),packed=counts,received=len(added),newIDs=trial.summary(added),
                independentDelta=True,fullIndependent=False,borrowedBase=True)
    write(work/'update.json',result)
    return result


def checkout(view,old,record):
    work=view.parent
    dest=work/'incoming.git'
    tip=record['candidate']
    assert record['private']==PIN and record['program']==digest(SELF)
    assert not git(dest,'remote') and git(dest,'rev-parse','HEAD').decode().strip()==tip
    files=run.p.step.files(dest,tip)
    prev=prior.change
    choose=prev.builder.check
    # Use the previous unscreened object view to validate its frozen selection only.
    names=choose.builder.baseline_names(run.h.p.step.files(view,choose.h.START),old)
    history=run.h.his.transitions(git(ROOT,*run.h.his.RAW[:-1],choose.h.BASE+'..'+PIN))
    names.update(n for _,chunk in history for n,*_ in chunk)
    removed=read(prev.inputs.SELF.with_suffix('.json'))['delta']['deleted']
    assert names-files.keys()==set(removed)
    names.difference_update(removed)
    names.update(n for n in files if n.startswith('labs/94-task-state/') and '/results/' not in n)
    names.update(n for n in files if n.startswith('labs/37-data-mixture-packing/outputs/cpu-float64-20260920/')
                 and n.endswith(('vocabulary.json','-events.jsonl')))
    names.update(['labs/54-small-sft/vocabulary.json','research/first-edition-review/reader-parts01-08-20261229.py',
                  'research/first-edition-review/part17_reader_zip.py','labs/23-language-generation/language_generation.py'])
    assert all(n in names for n in files if n.split('/')[0] in ['docs','tests','scripts','publishing','licenses','.github'])
    assert len(names)>10879 and not names&run.h.pr.clips
    root=work/'reader'
    assert not root.exists()
    git(dest,'worktree','add','--detach','--no-checkout',str(root),tip)
    selected=prev.base.source.builder.selector.checkout(root,old,files,names,tip)
    assert selected['selected']==len(names)
    assert not git(root,'remote') and digest(root/run.p.MANIFEST)==record['table']
    assert digest(root/run.h.pr.voice.ZIP)==run.h.pr.voice.CURRENT
    table=run.p.a.v.table(git(root,'show',tip+':'+run.p.a.v.TABLE))
    records=run.p.a.v.verify(table,run.p.a.v.load(root,tip,table))
    assert records==run.edition['build']['selection']['records'] and records['version']=='reader'
    prior.prev.verify(root,tip)
    write(work/'selected.json',dict(tip=tip,files=selected,records=records,driver=digest(SELF),
             selector=digest(prev.base.source.builder.selector.SELF)))
    print('checked out',selected,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run.h.b.repo.last.shell()
    view,repo=base.reopen(sys.argv[1])
    work=view.parent
    earlier(view,repo)
    proof=work/'update.json'
    if not proof.exists():
        prior_step=work/'continuation.json'
        data=read(prior_step) if prior_step.exists() else append(view,repo)
        assert data['program']==digest(SELF) and data['private']==PIN
        receive(view,repo,data)
    record=read(proof)
    if not (work/'selected.json').exists():
        checkout(view,Path(sys.argv[2]).resolve(strict=True),record)
